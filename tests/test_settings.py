from rowsetta.settings import Settings


def test_settings_repr_omits_gemini_api_key():
    marker = "synthetic-test-marker"
    assert marker not in repr(Settings(gemini_api_key=marker))


def test_empty_environment_values_fall_back_to_defaults(monkeypatch):
    # .env.example ships `GEMINI_MODEL=`; python-dotenv loads it as an empty string.
    for name in ("ROWSETTA_DB", "ROWSETTA_BACKEND", "OLLAMA_HOST", "OLLAMA_MODEL", "GEMINI_MODEL"):
        monkeypatch.setenv(name, "")

    settings = Settings.from_env()

    assert settings.db_path.name == "rowsetta.sqlite"
    assert settings.backend == "ollama"
    assert settings.ollama_host == "http://127.0.0.1:11434"
    assert settings.ollama_model == "qwen2.5-coder:7b-instruct-q4_K_M"
    assert settings.gemini_model == "gemini-3.5-flash-lite"  # free tier: 15 RPM, 500 RPD


def test_set_environment_values_override_defaults(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.setenv("ROWSETTA_BACKEND", "gemini")

    settings = Settings.from_env()

    assert (settings.gemini_model, settings.backend) == ("gemini-test", "gemini")
