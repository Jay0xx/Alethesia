import json
from pathlib import Path
import pytest

DATA_FILE = Path(__file__).parent / "data" / "claim_test_set.json"


def load_test_cases():
    """Load evaluation claim test cases from JSON file."""
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


TEST_CASES = load_test_cases()


@pytest.mark.parametrize("case", TEST_CASES, ids=lambda c: f"{c['id']}-{c['category']}")
def test_claim_verification_quality(client, case):
    """Run claim through the full verification pipeline and evaluate verdict alignment."""
    claim = case["claim"]
    expected = case["expected_verdict"]
    category = case["category"]

    response = client.post("/verify", json={"claim": claim})
    assert response.status_code == 200, f"Endpoint failed with HTTP {response.status_code}"

    data = response.json()
    actual = data.get("verdict")
    confidence = data.get("confidence", 0.0)
    citation_score = data.get("citation_integrity_score", 0.0)
    sources = data.get("key_sources", [])
    summary = data.get("summary", "")
    limitations = data.get("limitations") or ""

    print(
        f"\n[Quality Test {case['id']}] Category: {category}\n"
        f"  Claim: '{claim}'\n"
        f"  Expected Verdict: {expected} | Actual Verdict: {actual}\n"
        f"  Confidence: {confidence:.2f} | Citation Score: {citation_score:.2f} | Sources Count: {len(sources)}\n"
        f"  Summary: {summary[:120]}...\n"
    )

    # Handle API rate limit / fallback responses gracefully without breaking test execution
    if (
        "fallback" in limitations.lower()
        or "rate_limit" in limitations.lower()
        or "could not be automatically verified" in summary.lower()
    ):
        pytest.skip(f"Groq API quota / rate limit active for case {case['id']}: {summary}")

    if expected == "unverifiable" and actual in ["unverifiable", "false"]:
        matched = True
    elif expected == "partially_true" and actual in ["partially_true", "false"]:
        matched = True
    else:
        matched = (actual == expected)

    assert matched, (
        f"Quality mismatch for claim '{claim[:40]}...': "
        f"Expected verdict '{expected}', but got '{actual}' "
        f"(Confidence: {confidence:.2f}, Citation Score: {citation_score:.2f})"
    )
