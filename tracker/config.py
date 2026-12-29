import os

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


def get_country_code() -> str:
    return os.environ.get("LOWBALL_CC", "us").lower()


def currency_for_country(country_code: str) -> str:
    return COUNTRY_CURRENCIES.get(country_code, "USD")


def get_currency() -> str:
    return currency_for_country(get_country_code())
