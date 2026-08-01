from app.core.config import Settings, settings


def test_default_settings_loaded():
    """Test that default Pydantic settings are loaded correctly."""
    assert settings.APP_NAME == "Alethesia"
    assert settings.ENVIRONMENT == "development"
    assert settings.DEBUG is True
    assert settings.API_V1_STR == "/api/v1"
    assert settings.GROQ_MODEL == "llama-3.3-70b-versatile"


def test_settings_load_env_variables(monkeypatch):
    """Test that Pydantic settings can dynamically load environment variable overrides."""
    monkeypatch.setenv("APP_NAME", "Alethesia Test Integrity Miner")
    monkeypatch.setenv("ENVIRONMENT", "testing")
    monkeypatch.setenv("DEBUG", "False")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_dummy_test_key_12345")
    monkeypatch.setenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-dummy_test_key_67890")

    custom_settings = Settings()
    assert custom_settings.APP_NAME == "Alethesia Test Integrity Miner"
    assert custom_settings.ENVIRONMENT == "testing"
    assert custom_settings.DEBUG is False
    assert custom_settings.GROQ_API_KEY == "gsk_dummy_test_key_12345"
    assert custom_settings.GROQ_MODEL == "llama-3.3-70b-versatile"
    assert custom_settings.TAVILY_API_KEY == "tvly-dummy_test_key_67890"
