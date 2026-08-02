import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.evaluator import ClaimEvaluator


import argparse

def main():
    """Run Alethesia claim verification quality evaluation benchmark from CLI."""
    parser = argparse.ArgumentParser(description="Run Alethesia claim verification quality benchmark.")
    parser.add_argument(
        "--test-set",
        type=str,
        default=None,
        help="Path to JSON test dataset file."
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock resolution for quota-constrained rate limit testing."
    )
    args = parser.parse_args()

    test_set_path = args.test_set
    if not test_set_path:
        test_set_path = PROJECT_ROOT / "tests" / "data" / "claim_test_set.json"

    print(f"Initializing Alethesia Claim Verification Benchmark Engine using dataset: {Path(test_set_path).name}\n")
    evaluator = ClaimEvaluator(test_set_path=test_set_path)
    try:
        report = evaluator.evaluate(mock_offline=args.mock)
        rendered_text = evaluator.render_report_text(report)
        print(rendered_text)

    except Exception as e:
        print(f"Evaluation failed with error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

