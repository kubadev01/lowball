from tracker.checker import CheckResult
from tracker.models import PriceInfo


def format_price(amount: int, currency: str) -> str:
    return f"{amount // 100}.{amount % 100:02d} {currency}"


def build_alerts(
    names: dict[str, str], prices: dict[str, PriceInfo], result: CheckResult
) -> list[str]:
    alerts = []
    for app_id in dict.fromkeys(result.new_lows + result.below_target):
        info = prices[app_id]
        reasons = []
        if app_id in result.new_lows:
            reasons.append("new minimum price")
        if app_id in result.below_target:
            reasons.append("at or below your target")
        price = format_price(info.final, info.currency)
        alerts.append(f"{names[app_id]}: {price} ({', '.join(reasons)})")
    return alerts
