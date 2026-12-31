from tracker import config

# --- load_config ---


def test_load_config_returns_empty_when_no_file(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "nonexistent" / "config.toml")
    assert config.load_config() == {}


def test_load_config_reads_toml_file(tmp_path, monkeypatch):
    cfg = tmp_path / "config.toml"
    cfg.write_text('country_code = "pl"\n')
    monkeypatch.setattr(config, "CONFIG_PATH", cfg)
    assert config.load_config() == {"country_code": "pl"}


def test_load_config_ignores_malformed_file(tmp_path, monkeypatch):
    cfg = tmp_path / "config.toml"
    cfg.write_text("this is not valid toml [[[")
    monkeypatch.setattr(config, "CONFIG_PATH", cfg)
    assert config.load_config() == {}


# --- get_country_code (priority chain) ---


def test_country_code_default_when_no_env_no_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LOWBALL_CC", raising=False)
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "nonexistent.toml")
    assert config.get_country_code() == "us"


def test_country_code_from_config_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LOWBALL_CC", raising=False)
    cfg = tmp_path / "config.toml"
    cfg.write_text('country_code = "pl"\n')
    monkeypatch.setattr(config, "CONFIG_PATH", cfg)
    assert config.get_country_code() == "pl"


def test_country_code_env_overrides_config_file(tmp_path, monkeypatch):
    monkeypatch.setenv("LOWBALL_CC", "pl")
    cfg = tmp_path / "config.toml"
    cfg.write_text('country_code = "de"\n')
    monkeypatch.setattr(config, "CONFIG_PATH", cfg)
    assert config.get_country_code() == "pl"


def test_country_code_normalized_to_lowercase(monkeypatch):
    monkeypatch.setenv("LOWBALL_CC", "PL")
    assert config.get_country_code() == "pl"


def test_currency_for_known_countries():
    assert config.currency_for_country("pl") == "PLN"
    assert config.currency_for_country("us") == "USD"
    assert config.currency_for_country("gb") == "GBP"
    assert config.currency_for_country("de") == "EUR"
    assert config.currency_for_country("jp") == "JPY"
    assert config.currency_for_country("br") == "BRL"


def test_currency_for_unknown_country_falls_back_to_usd():
    assert config.currency_for_country("xx") == "USD"


def test_get_currency_uses_country_code(monkeypatch):
    monkeypatch.setenv("LOWBALL_CC", "pl")
    assert config.get_currency() == "PLN"


def test_get_currency_default_is_usd(monkeypatch):
    monkeypatch.delenv("LOWBALL_CC", raising=False)
    assert config.get_currency() == "USD"


# --- database_path (priority chain) ---


def test_db_path_env_overrides_config_file(tmp_path, monkeypatch):
    env_path = tmp_path / "from_env.db"
    monkeypatch.setenv("LOWBALL_DB", str(env_path))
    cfg = tmp_path / "config.toml"
    cfg.write_text(f'db_path = "{tmp_path / "from_file.db"}"\n')
    monkeypatch.setattr(config, "CONFIG_PATH", cfg)
    assert config.database_path() == env_path


def test_db_path_from_config_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LOWBALL_DB", raising=False)
    file_path = tmp_path / "from_file.db"
    cfg = tmp_path / "config.toml"
    cfg.write_text(f'db_path = "{file_path}"\n')
    monkeypatch.setattr(config, "CONFIG_PATH", cfg)
    assert config.database_path() == file_path


def test_db_path_default_when_no_env_no_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LOWBALL_DB", raising=False)
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "nonexistent.toml")
    monkeypatch.setattr("typer.get_app_dir", lambda _: str(tmp_path))
    result = config.database_path()
    assert result == tmp_path / "lowball.db"
