import pytest

from tracker.models import PriceInfo
from tracker.stores.base import Store


def test_store_cannot_be_instantiated():
    with pytest.raises(TypeError):
        Store()


def test_subclass_without_fetch_price_cannot_be_instantiated():
    class Subclass(Store):
        pass

    with pytest.raises(TypeError):
        Subclass()


def test_subclass_with_both_methods_works():
    test_product = PriceInfo(
        final=1999, initial=1999, discount_percent=0, currency="USD"
    )

    test_name = "example name"

    class Subclass(Store):
        def fetch_price(self, product_id: str) -> PriceInfo | None:
            return test_product

        def fetch_name(self, product_id: str) -> str:
            return test_name

    test_store = Subclass()

    info = test_store.fetch_price("example id")
    name = test_store.fetch_name("example id")
    assert info == test_product
    assert name == test_name


def test_store_without_fetch_name_cannot_be_created():
    class Subclass(Store):
        def fetch_price(self, product_id: str) -> PriceInfo | None:
            return

    with pytest.raises(TypeError):
        Subclass()
