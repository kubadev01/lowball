import httpx
import pytest

from tracker.models import PriceInfo
from tracker.stores import steam
from tracker.stores.base import ProductNotFoundError, Store


def fake_get(status_code, json_body, captured=None):
    def _get(url, params, timeout):
        if captured is not None:
            captured.update(params)
        request = httpx.Request("GET", url, params=params)
        return httpx.Response(status_code, json=json_body, request=request)

    return _get


def test_returns_price_info_for_paid_game(monkeypatch):
    body = {
        "123": {
            "success": True,
            "data": {
                "price_overview": {
                    "final": 4999,
                    "initial": 9999,
                    "discount_percent": 50,
                    "currency": "PLN",
                }
            },
        }
    }

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))

    result = store.fetch_price("123")

    assert result == PriceInfo(
        final=4999, initial=9999, discount_percent=50, currency="PLN"
    )


def test_returns_none_for_free_game(monkeypatch):
    body = {
        "123": {
            "success": True,
            "data": [],
        }
    }

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))

    result = store.fetch_price("123")

    assert result is None


def test_raises_for_unknown_game(monkeypatch):
    body = {
        "123": {
            "success": False,
        }
    }

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))

    with pytest.raises(steam.GameNotFoundError):
        store.fetch_price("123")


def test_raises_on_server_error(monkeypatch):
    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(500, {}))

    with pytest.raises(httpx.HTTPStatusError):
        store.fetch_price("123")


def test_steam_store_is_a_store():
    store = steam.SteamStore()
    assert isinstance(store, Store)


def test_unknown_game_is_product_not_found(monkeypatch):
    body = {
        "123": {
            "success": False,
        }
    }

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))

    with pytest.raises(ProductNotFoundError):
        store.fetch_price("123")


def test_fetch_name_returns_game_name(monkeypatch):
    body = {
        "1200": {"success": True, "data": {"type": "game", "name": "Red Orchestra"}}
    }

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))
    name = store.fetch_name("1200")
    assert name == "Red Orchestra"


def test_fetch_name_works_for_free_game(monkeypatch):
    body = {
        "120": {
            "success": True,
            "data": {"type": "game", "name": "Devil", "is_free": True},
        }
    }

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))
    name = store.fetch_name("120")
    assert name == "Devil"


def test_fetch_name_asks_for_basic_filter(monkeypatch):
    body = {
        "120": {
            "success": True,
            "data": {"type": "game", "name": "Devil", "is_free": True},
        }
    }
    captured = {}

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body, captured))
    store.fetch_name("120")
    assert captured["filters"] == "basic"
    assert captured["appids"] == "120"


def test_default_cc_is_us():
    store = steam.SteamStore()
    assert store.cc == "us"


def test_fetch_price_sends_configured_cc(monkeypatch):
    body = {
        "123": {
            "success": True,
            "data": {
                "price_overview": {
                    "final": 4999,
                    "initial": 9999,
                    "discount_percent": 50,
                    "currency": "PLN",
                }
            },
        }
    }
    captured = {}

    store = steam.SteamStore(country_code="pl")
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body, captured))
    store.fetch_price("123")
    assert captured["cc"] == "pl"


def test_fetch_name_sends_configured_cc(monkeypatch):
    body = {
        "120": {
            "success": True,
            "data": {"type": "game", "name": "Devil", "is_free": True},
        }
    }
    captured = {}

    store = steam.SteamStore(country_code="gb")
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body, captured))
    store.fetch_name("120")
    assert captured["cc"] == "gb"


def test_fetch_name_unknown_game_raises(monkeypatch):
    body = {"001": {"success": False}}

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(200, body))

    with pytest.raises(ProductNotFoundError):
        store.fetch_name("001")


def test_fetch_name_server_error_raises(monkeypatch):
    body = {}

    store = steam.SteamStore()
    monkeypatch.setattr(steam.httpx, "get", fake_get(500, body))

    with pytest.raises(httpx.HTTPStatusError):
        store.fetch_name("123")


@pytest.mark.parametrize(
    ["url", "expected"],
    [
        ("https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO/", "3058630"),
        ("https://store.steampowered.com/app/3058630", "3058630"),
        (
            "https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO?l=polish",
            "3058630",
        ),
    ],
    ids=["with-name", "without-name", "with-query"],
)
def test_parse_app_id_returns_id(url, expected):
    assert steam.parse_app_id(url) == expected


@pytest.mark.parametrize(
    ["url"],
    [
        ("https://www.gog.com/...",),
        ("https://store.steampowered.com/bundle/123/",),
        ("https://store.steampowered.com/app/abc/",),
        ("https://store.steampowered.com",),
    ],
    ids=["other-domain", "bundle", "non-numeric", "homepage"],
)
def test_parse_app_id_rejects_invalid_url(url):
    with pytest.raises(steam.UnsupportedUrlError):
        steam.parse_app_id(url)
