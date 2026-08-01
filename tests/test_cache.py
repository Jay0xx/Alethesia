import pytest
from app.models.verification import AtomicClaim, VerifyResponse
from app.services.cache_service import (
    generate_cache_key,
    get_cached_verification,
    set_cached_verification,
)


class MockRedisDict:
    """In-memory dictionary mock simulating Redis for isolated unit testing."""

    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, ex=None, **kwargs):
        self.store[key] = value

    def setex(self, key, ttl, value):
        self.store[key] = value


def test_generate_cache_key():
    """Test deterministic SHA256 cache key generation."""
    key1 = generate_cache_key("Quantum supremacy demonstrated", "Physics")
    key2 = generate_cache_key("  quantum supremacy demonstrated  ", "physics  ")
    key3 = generate_cache_key("Quantum supremacy demonstrated", "Chemistry")

    assert key1.startswith("alethesia:verify:")
    assert key1 == key2  # Case & whitespace normalization
    assert key1 != key3  # Different context yields different key


def test_redis_cache_set_and_get(monkeypatch):
    """Test writing and reading VerifyResponse using in-memory mock Redis client."""
    mock_redis = MockRedisDict()
    monkeypatch.setattr("app.services.cache_service.get_redis_client", lambda: mock_redis)

    sample_response = VerifyResponse(
        verdict="true",
        confidence=0.98,
        summary="Quantum supremacy demonstrated in 2019 experiment.",
        citation_integrity_score=0.92,
        atomic_claims=[
            AtomicClaim(
                statement="Sycamore processor solved problem in 200s",
                status="supported",
                evidence="Nature paper 2019",
                citations=["https://doi.org/10.1038/s41586-019-1666-5"],
            )
        ],
        key_sources=["https://doi.org/10.1038/s41586-019-1666-5"],
        contradictions=[],
        limitations=None,
    )

    claim = "Google Sycamore achieved quantum supremacy in 2019."
    context = "Quantum Computing"

    # Save to mock cache
    saved = set_cached_verification(claim=claim, response=sample_response, context=context)
    assert saved is True

    # Retrieve from mock cache
    cached_resp = get_cached_verification(claim=claim, context=context)
    assert cached_resp is not None
    assert cached_resp.verdict == "true"
    assert cached_resp.confidence == 0.98
    assert cached_resp.summary == sample_response.summary


def test_verify_endpoint_uses_cache(monkeypatch, client):
    """Test that POST /verify returns cached response on subsequent identical request without calling Groq."""
    mock_redis = MockRedisDict()
    monkeypatch.setattr("app.services.cache_service.get_redis_client", lambda: mock_redis)

    call_count = {"count": 0}

    def mock_groq_pipeline(payload):
        call_count["count"] += 1
        return VerifyResponse(
            verdict="true",
            confidence=0.9,
            summary=f"Groq invocation count: {call_count['count']}",
            citation_integrity_score=0.85,
            atomic_claims=[],
            key_sources=[],
            contradictions=[],
        )

    monkeypatch.setattr("app.api.v1.endpoints.verify.verify_claim_with_groq", mock_groq_pipeline)

    payload = {"claim": "Light speed is invariant.", "context": "Special Relativity"}

    # First request: Cache miss -> invokes Groq pipeline
    resp1 = client.post("/verify", json=payload)
    assert resp1.status_code == 200
    assert resp1.json()["summary"] == "Groq invocation count: 1"
    assert call_count["count"] == 1

    # Second request: Cache hit -> returns cached response without invoking Groq pipeline
    resp2 = client.post("/verify", json=payload)
    assert resp2.status_code == 200
    assert resp2.json()["summary"] == "Groq invocation count: 1"
    assert call_count["count"] == 1  # Groq pipeline was NOT called again


def test_redis_unavailable_does_not_crash_endpoint(monkeypatch, client):
    """Test that when Redis raises errors or is unreachable, /verify runs the pipeline cleanly."""
    # Force Redis client to return None (simulating connection failure)
    monkeypatch.setattr("app.services.cache_service.get_redis_client", lambda: None)

    monkeypatch.setattr(
        "app.api.v1.endpoints.verify.verify_claim_with_groq",
        lambda payload: VerifyResponse(
            verdict="partially_true",
            confidence=0.75,
            summary="Fallback run when Redis down.",
            citation_integrity_score=0.70,
            atomic_claims=[],
            key_sources=[],
            contradictions=[],
        ),
    )

    payload = {"claim": "Gravitational lensing bends starlight."}
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    assert response.json()["verdict"] == "partially_true"
