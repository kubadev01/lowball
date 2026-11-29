from tracker.alerts import build_alerts, format_price
from tracker.checker import CheckResult
from tracker.models import PriceInfo


def test_format_price_with_cents():
    assert format_price(8999, "USD") == "89.99 USD"


def test_format_price_pads_single_digit_cents():
    assert format_price(905, "USD") == "9.05 USD"


def test_new_low_alert():
    names = {"001": "example1"}
    prices = {"001": PriceInfo(9999, 9999, 0, "USD")}
    result = CheckResult(
        recorded=1, failed=[], new_lows=["001"], below_target=[], prices=prices
    )
    alerts = build_alerts(names, prices, result)
    assert len(alerts) == 1
    assert "example1" in alerts[0]
    assert "99.99 USD" in alerts[0]
    assert "minimum" in alerts[0]


def test_below_target_alert():
    names = {"001": "example1"}
    prices = {"001": PriceInfo(9999, 9999, 0, "USD")}
    result = CheckResult(
        recorded=1, failed=[], new_lows=[], below_target=["001"], prices=prices
    )
    alerts = build_alerts(names, prices, result)
    assert len(alerts) == 1
    assert "example1" in alerts[0]
    assert "99.99 USD" in alerts[0]
    assert "target" in alerts[0]


def test_game_in_both_lists_gets_one_alert():
    names = {"001": "example1"}
    prices = {"001": PriceInfo(9999, 9999, 0, "USD")}
    result = CheckResult(
        recorded=1, failed=[], new_lows=["001"], below_target=["001"], prices=prices
    )
    alerts = build_alerts(names, prices, result)
    assert len(alerts) == 1
    assert "example1" in alerts[0]
    assert "99.99 USD" in alerts[0]
    assert "minimum" in alerts[0]
    assert "target" in alerts[0]


def test_no_alerts_when_no_lows_or_targets():
    names = {"001": "example1"}
    prices = {"001": PriceInfo(9999, 9999, 0, "USD")}
    result = CheckResult(
        recorded=1, failed=[], new_lows=[], below_target=[], prices=prices
    )
    assert build_alerts(names, prices, result) == []
