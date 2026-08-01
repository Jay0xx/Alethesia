from pathlib import Path
import yaml

MINER_YAML_PATH = Path(__file__).parent.parent / "miner.yaml"


def test_miner_yaml_exists_and_valid():
    """Verify that miner.yaml exists, is valid YAML, and contains all required Telegraph miner fields."""
    assert MINER_YAML_PATH.exists(), "miner.yaml does not exist in project root"

    with open(MINER_YAML_PATH, "r", encoding="utf-8") as f:
        spec = yaml.safe_load(f)

    assert isinstance(spec, dict), "miner.yaml did not parse into a dictionary"

    # Required top-level fields
    assert spec.get("name") == "Alethesia"
    assert "version" in spec
    assert "description" in spec
    assert "endpoint" in spec
    assert "supported_intents" in spec
    assert isinstance(spec["supported_intents"], list)
    assert len(spec["supported_intents"]) > 0

    # Schema definitions
    assert "input_schema" in spec
    assert "output_schema" in spec
    assert spec["input_schema"]["type"] == "object"
    assert spec["output_schema"]["type"] == "object"

    # Pricing definition
    assert "pricing" in spec
    assert "model" in spec["pricing"]
