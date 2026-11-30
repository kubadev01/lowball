import httpx

from tracker.models import PriceInfo
from tracker.stores.base import ProductNotFoundError, Store

APPDETAILS_URL = "https://store.steampowered.com/api/appdetails"


class GameNotFoundError(ProductNotFoundError):
    """Steam has no game with the given app ID."""


class SteamStore(Store):
    """Fetch prices and names of Steam games
    from the public appdetails API.
    """

    def fetch_price(self, product_id: str) -> PriceInfo | None:
        response = httpx.get(
            APPDETAILS_URL,
            params={"appids": product_id, "cc": "pl", "filters": "price_overview"},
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
            params={"appids": product_id, "cc": "pl", "filters": "basic"},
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
