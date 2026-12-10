import re
from decimal import Decimal

_PRICE_RE = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")


def parse_price(text: str) -> int:
    """Convert a price like to an amount in the smallest unit.

    Raise ValueError if the text is not a non-negative number
    with at most two decimal places, using a dot as the separator.
    """
    if not _PRICE_RE.fullmatch(text):
        raise ValueError(f"Invalid price format: {text!r}")

    return int(Decimal(text) * 100)
