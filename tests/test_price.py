import pytest

from tracker import price


@pytest.mark.parametrize(
    ["text", "expected"],
    [("49.99", 4999), ("50", 5000), ("0.5", 50), ("0", 0), ("49.9", 4990)],
    ids=[
        "two_decimals",
        "integer_string",
        "single_decimal_sub_one",
        "zero",
        "single_decimal",
    ],
)
def test_parse_price(text, expected):
    assert price.parse_price(text) == expected


@pytest.mark.parametrize(
    ["text"],
    [
        ("-5",),
        ("abc",),
        ("1.999",),
        ("",),
        ("49,99",),
        ("nan",),
        ("inf",),
    ],
    ids=[
        "negative_value",
        "non_numeric",
        "too_many_decimals",
        "empty_string",
        "comma_decimal_separator",
        "nan",
        "infinity",
    ],
)
def test_parse_price_raises(text):
    with pytest.raises(ValueError):
        price.parse_price(text)
