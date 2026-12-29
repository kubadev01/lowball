from urllib.parse import urlparse

import httpx

from tracker.models import PriceInfo
from tracker.stores.base import ProductNotFoundError, Store

APPDETAILS_URL = "https://store.steampowered.com/api/appdetails"


class UnsupportedUrlError(ValueError):
    """Raised when the url is not a valid link to a game on Steam."""


class GameNotFoundError(ProductNotFoundError):
    """Steam has no game with the given app ID."""


def parse_app_id(url: str) -> str:
    """Return the app ID from the url or raise UnsupportedUrlError
    if url can't be parsed correctly.
    """
    parsed = urlparse(url)
    parts = parsed.path.split("/")
    if (
        parsed.netloc == "store.steampowered.com"
        and len(parts) >= 3
        and parts[1] == "app"
        and parts[2].isdigit()
    ):
        return parts[2]
    raise UnsupportedUrlError(url)


class SteamStore(Store):
    """Fetch prices and names of Steam games
    from the public appdetails API.
    """

    def __init__(self, country_code: str = "us"):
        self.cc = country_code

    def fetch_price(self, product_id: str) -> PriceInfo | None:
        response = httpx.get(
            APPDETAILS_URL,
            params={"appids": product_id, "cc": self.cc, "filters": "price_overview"},
            timeout=10.0,
        )

        response.raise_for_status()

        game = response.json()[product_id]
        if not game["success"]:
            raise GameNotFoundError(product_id)

        game_data = game["data"]
        if not game_data:
            return None

        overview = game_data["price_overview"]
        return PriceInfo(
            final=overview["final"],
            initial=overview["initial"],
            discount_percent=overview["discount_percent"],
            currency=overview["currency"],
        )

    def fetch_name(self, product_id: str) -> str:
        response = httpx.get(
            APPDETAILS_URL,
            params={"appids": product_id, "cc": self.cc, "filters": "basic"},
            timeout=10.0,
        )

        response.raise_for_status()
        product = response.json()[product_id]
        if not product["success"]:
            raise GameNotFoundError(product_id)

        return product["data"]["name"]


if __name__ == "__main__":
    store = SteamStore()
    for app_id in ["1091500", "570", "1"]:
        try:
            print(app_id, store.fetch_name(app_id), store.fetch_price(app_id))
        except httpx.HTTPError as error:
            print(f"{app_id}: network error ({error})")
        except GameNotFoundError:
            print(f"{app_id}: game not found")
