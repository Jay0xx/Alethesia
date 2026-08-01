import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.evaluator import ClaimEvaluator


def main():
    """Run Alethesia claim verification quality evaluation benchmark from CLI."""
    print("Initializing Alethesia Claim Verification Benchmark Engine...\n")
    evaluator = ClaimEvaluator()
    try:
        report = evaluator.evaluate()
        rendered_text = evaluator.render_report_text(report)
        print(rendered_text)
    except Exception as e:
        print(f"Evaluation failed with error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
