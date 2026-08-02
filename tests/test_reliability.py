import pytest
from app.models.verification import VerifyRequest, VerifyResponse
from app.services.groq_service import extract_and_parse_json, verify_claim_with_groq


def test_extract_and_parse_json_valid():
    """Test extracting and parsing valid JSON text with markdown code fences."""
    raw_text = """```json
    {
        "verdict": "true",
        "confidence": 0.95,
        "summary": "Verified fact.",
        "citation_integrity_score": 0.90,
        "atomic_claims": [
            {
                "statement": "Fact A",
                "status": "supported",
                "evidence": "Evidence A",
                "citations": ["https://example.org"]
            }
        ],
        "key_sources": ["https://example.org"],
        "contradictions": [],
        "limitations": null
    }
    ```"""
    parsed = extract_and_parse_json(raw_text)
    assert isinstance(parsed, VerifyResponse)
    assert parsed.verdict == "true"
    assert parsed.confidence == 0.95


def test_extract_and_parse_json_invalid():
    """Test extract_and_parse_json returning None on malformed JSON."""
    assert extract_and_parse_json("Not JSON at all") is None
    assert extract_and_parse_json('{"verdict": "invalid_status"}') is None


def test_retrieval_services_exceptions_fallback(monkeypatch, client):
    """Test that pipeline handles Tavily and OpenAlex exceptions without crashing."""
    # Force Tavily and OpenAlex to raise exceptions
    monkeypatch.setattr(
        "app.services.retrieval_service.search_tavily",
        lambda query: (_ for _ in ()).throw(RuntimeError("Tavily network timeout")),
    )
    monkeypatch.setattr(
        "app.services.retrieval_service.search_openalex",
        lambda query: (_ for _ in ()).throw(ConnectionError("OpenAlex DNS failure")),
    )

    request_payload = {"claim": "Gravitational waves exist."}
    response = client.post("/verify", json=request_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]


def test_groq_malformed_output_fallback(monkeypatch, client):
    """Test that malformed output from Groq triggers 1-shot retry and fallback cleanly to unverifiable."""

    class MockChoice:
        def __init__(self, content):
            self.message = type("Message", (), {"content": content})()

    class MockCompletion:
        def __init__(self, content):
            self.choices = [MockChoice(content)]

    class MockGroqClient:
        def __init__(self):
            self.chat = type(
                "Chat",
                (),
                {
                    "completions": type(
                        "Completions",
                        (),
                        {
                            "create": lambda **kwargs: MockCompletion("Invalid non-json response text")
                        },
                    )()
                },
            )()

    monkeypatch.setattr("app.services.groq_service.get_groq_client", lambda: MockGroqClient())

    request_payload = {"claim": "Unverifiable random statement"}
    response = client.post("/verify", json=request_payload)
    assert response.status_code == 200
    data = response.json()

    # Must return valid VerifyResponse with verdict="unverifiable"
    assert data["verdict"] == "unverifiable"
    assert data["confidence"] == 0.0
    assert data["citation_integrity_score"] == 0.0
    assert "limitations" in data


def test_empty_retrieval_sources_returns_valid_schema(monkeypatch, client):
    """Test verify pipeline when both Tavily and OpenAlex return empty source lists."""
    monkeypatch.setattr("app.services.retrieval_service.search_tavily", lambda q: [])
    monkeypatch.setattr("app.services.retrieval_service.search_openalex", lambda q: [])


    payload = {"claim": "An obscure unrecorded claim."}
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]
    assert 0.0 <= data["confidence"] <= 1.0
