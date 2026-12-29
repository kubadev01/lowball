from tracker import config


def test_default_country_code(monkeypatch):
    monkeypatch.delenv("LOWBALL_CC", raising=False)
    assert config.get_country_code() == "us"


def test_country_code_from_env(monkeypatch):
    monkeypatch.setenv("LOWBALL_CC", "pl")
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
