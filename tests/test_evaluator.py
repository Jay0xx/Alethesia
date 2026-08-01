from app.evaluation.evaluator import ClaimEvaluator, EvaluationReport


def test_claim_evaluator_instantiation():
    """Test instantiating ClaimEvaluator and loading default test set."""
    evaluator = ClaimEvaluator()
    cases = evaluator.load_test_cases()
    assert isinstance(cases, list)
    assert len(cases) >= 10


def test_evaluation_report_formatting():
    """Test rendering text report from EvaluationReport data."""
    report = EvaluationReport(
        total_cases=2,
        correct_predictions=2,
        overall_accuracy=100.0,
        category_metrics={"clearly_true": {"total": 2, "correct": 2, "accuracy": 100.0, "fallbacks": 0}},
        avg_confidence_correct=0.95,
        avg_confidence_incorrect=0.0,
        avg_citation_score=0.90,
        fallback_count=0,
        case_results=[
            {
                "id": "TC-001",
                "category": "clearly_true",
                "claim": "Water boils at 100C",
                "expected": "true",
                "actual": "true",
                "correct": True,
                "confidence": 0.95,
                "citation_score": 0.90,
                "sources_count": 5,
                "is_fallback": False,
                "summary": "Water boiling point verified.",
            }
        ],
    )
    evaluator = ClaimEvaluator()
    text = evaluator.render_report_text(report)
    assert "ALETHESIA CLAIM VERIFICATION QUALITY REPORT" in text
    assert "100.0%" in text
    assert "[TC-001]" in text
