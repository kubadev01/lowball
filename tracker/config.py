import os
import tomllib
from pathlib import Path

import typer

CONFIG_PATH = Path(typer.get_app_dir("lowball")) / "config.toml"

COUNTRY_CURRENCIES = {
    "ar": "ARS",
    "au": "AUD",
    "br": "BRL",
    "ca": "CAD",
    "ch": "CHF",
    "cl": "CLP",
    "cn": "CNY",
    "co": "COP",
    "cr": "CRC",
    "de": "EUR",
    "es": "EUR",
    "fr": "EUR",
    "gb": "GBP",
    "id": "IDR",
    "il": "ILS",
    "in": "INR",
    "it": "EUR",
    "jp": "JPY",
    "kr": "KRW",
    "kw": "KWD",
    "kz": "KZT",
    "mx": "MXN",
    "my": "MYR",
    "nl": "EUR",
    "no": "NOK",
    "nz": "NZD",
    "pe": "PEN",
    "ph": "PHP",
    "pl": "PLN",
    "qa": "QAR",
    "ru": "RUB",
    "sa": "SAR",
    "se": "SEK",
    "sg": "SGD",
    "th": "THB",
    "tr": "TRY",
    "tw": "TWD",
    "ua": "UAH",
    "ae": "AED",
    "us": "USD",
    "uy": "UYU",
    "vn": "VND",
    "za": "ZAR",
}


def load_config() -> dict:
    try:
        with open(CONFIG_PATH, "rb") as f:
            return tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        return {}


def get_country_code() -> str:
    env = os.environ.get("LOWBALL_CC")
    if env:
        return env.lower()

    cfg = load_config()
    if "country_code" in cfg:
        return str(cfg["country_code"]).lower()

    return "us"


def database_path() -> Path:
    env_db = os.environ.get("LOWBALL_DB")
    if env_db:
        return Path(env_db).expanduser()

    cfg = load_config()
    if "db_path" in cfg:
        return Path(cfg["db_path"]).expanduser()

    app_dir = Path(typer.get_app_dir("lowball"))
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir / "lowball.db"


def currency_for_country(country_code: str) -> str:
    return COUNTRY_CURRENCIES.get(country_code, "USD")


def get_currency() -> str:
    return currency_for_country(get_country_code())
