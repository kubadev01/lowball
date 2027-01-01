import sqlite3
import time
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as get_version
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from tracker import alerts, checker, config, db, price
from tracker.stores import steam
from tracker.stores.base import ProductNotFoundError, Store

app = typer.Typer(no_args_is_help=True)

MISSING = "–"


def _run_check() -> list[str] | None:
    """Run a single price check. Returns None if no games are tracked."""
    db_path = database_path()
    conn = db.connect(db_path)

    try:
        products = db.list_games(conn)
        if not products:
            return None
        result = checker.check_prices(conn, get_store(), utc_now())
    finally:
        conn.close()

    names = dict(products)
    return alerts.build_alerts(names, result)


def get_app_version() -> str:
    try:
        return get_version("lowball")
    except PackageNotFoundError:
        return "0.0.0-dev"


def database_path() -> Path:
    return config.database_path()


def get_store() -> Store:
    """Return the store the CLI fetches products from."""
    return steam.SteamStore(country_code=config.get_country_code())


def utc_now() -> datetime:
    """Return current time in UTC."""
    return datetime.now(UTC)


@app.command()
def version() -> None:
    """Print the version of lowball."""
    typer.echo(f"lowball {get_app_version()}")


@app.command("list")
def list_products() -> None:
    """List the tracked products."""
    db_path = database_path()
    conn = db.connect(db_path)
    try:
        products = db.list_games_overview(conn)
    finally:
        conn.close()
    if not products:
        typer.echo("No games tracked yet.")
        return

    table = Table(
        "App ID", "Name", "Target", "Lowest Price", title="Tracked products list"
    )
    for app_id, name, target, lowest_price in products:
        table.add_row(
            app_id,
            name,
            alerts.format_price(target, config.get_currency())
            if target is not None
            else MISSING,
            alerts.format_price(lowest_price, config.get_currency())
            if lowest_price is not None
            else MISSING,
        )

    console = Console()
    console.print(table)


@app.command()
def add(
    url: str,
    target: str | None = typer.Option(
        None, help="Alert when the price drops to this amount, e.g. 49.99."
    ),
) -> None:
    """Add the product to tracked products list."""
    target_amount = None
    if target is not None:
        try:
            target_amount = price.parse_price(target)
        except ValueError:
            raise typer.BadParameter(
                message="Invalid price format.", param_hint="--target"
            ) from None

    try:
        app_id = steam.parse_app_id(url)
        store = get_store()
        name = store.fetch_name(app_id)
    except ProductNotFoundError:
        typer.echo("Game not found.", err=True)
        raise typer.Exit(code=1) from None
    except steam.UnsupportedUrlError:
        typer.echo(
            "The store is not currently supported or the url is incorrect.", err=True
        )
        raise typer.Exit(code=1) from None

    db_path = database_path()
    conn = db.connect(db_path)

    try:
        db.add_game(conn, app_id, name)
        if target_amount is not None:
            db.set_target_price(conn, app_id, target_amount)
    except sqlite3.IntegrityError:
        typer.echo("The game is already being tracked.", err=True)
        raise typer.Exit(code=1) from None
    finally:
        conn.close()

    announcement = f"{name} was added to your list"
    if target_amount is not None:
        formatted = alerts.format_price(target_amount, config.get_currency())
        announcement += f" with target price {formatted}."
    else:
        announcement += "."

    typer.echo(announcement)


@app.command()
def check() -> None:
    """Check the prices of the products in your tracked products list."""
    alerts_list = _run_check()

    if alerts_list is None:
        typer.echo("The tracked games list is empty.")
    elif not alerts_list:
        typer.echo("None of the tracked products have become cheaper.")
    else:
        for alert in alerts_list:
            typer.echo(alert)
        raise typer.Exit(code=1)


def _validate_interval(value: int) -> int:
    if value <= 0:
        raise typer.BadParameter("Interval must be a positive number of seconds.")
    return value


@app.command()
def watch(
    interval: int = typer.Option(
        3600, help="Seconds between checks.", callback=_validate_interval
    ),
) -> None:
    """Periodically check prices. Press Ctrl+C to stop."""
    alerts_list = _run_check()
    if alerts_list is None:
        typer.echo("The tracked games list is empty.")
        return

    try:
        while True:
            if not alerts_list:
                typer.echo("None of the tracked products have become cheaper.")
            else:
                for alert in alerts_list:
                    typer.echo(alert)
            time.sleep(interval)
            alerts_list = _run_check()
    except KeyboardInterrupt:
        typer.echo("\nStopped watching.")


@app.command()
def target(
    app_id: str,
    new_target_price: str | None = typer.Argument(
        None, help="New target price, e.g. 49.99."
    ),
    clear: bool = typer.Option(False, "--clear", help="Remove the target price."),
) -> None:
    """Set or clear the target price of a tracked game."""

    if new_target_price is None and not clear:
        raise typer.BadParameter(
            message="Provide a target price or use --clear to remove it."
        )

    if new_target_price is not None and clear:
        raise typer.BadParameter(
            message="A target price and --clear cannot be used together."
        )

    parsed_price = None
    if not clear:
        try:
            parsed_price = price.parse_price(new_target_price)
        except ValueError:
            raise typer.BadParameter(
                "Invalid price format.", param_hint="PRICE"
            ) from None

    db_path = database_path()
    conn = db.connect(db_path)

    try:
        found = db.set_target_price(conn, app_id, parsed_price)
        latest = db.latest_price(conn, app_id)
    finally:
        conn.close()

    if not found:
        typer.echo(f"Product {app_id} was not found.", err=True)
        raise typer.Exit(code=1)

    if clear:
        typer.echo("Product target price has been cleared.")
        return

    if latest is not None and latest <= parsed_price:
        typer.echo("The product price is already below or equal to the target.")

    formatted_price = alerts.format_price(parsed_price, config.get_currency())
    typer.echo(f"Product target price has been set to {formatted_price}.")


@app.command()
def remove(
    app_id: str = typer.Argument(..., help="Steam app ID of the game to remove."),
) -> None:
    """Remove a product from the tracked products list."""
    db_path = database_path()
    conn = db.connect(db_path)

    try:
        name = dict(db.list_games(conn)).get(app_id)
        found = db.remove_game(conn, app_id)
    finally:
        conn.close()

    if not found:
        typer.echo(f"Product {app_id} was not found.", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"{name} has been removed from your list.")


@app.command()
def history(
    app_id: str = typer.Argument(..., help="Steam app ID of the game."),
    all_: bool = typer.Option(
        False, "--all", help="Show every recorded price instead of the latest 3."
    ),
):
    """Show the price history of a tracked game."""

    db_path = database_path()
    conn = db.connect(db_path)

    try:
        rows = db.price_history(conn, app_id, None if all_ else 3)
    finally:
        conn.close()

    if not rows:
        typer.echo(f"Product {app_id} was not found.", err=True)
        raise typer.Exit(code=1)
    elif rows[0][2] is None:
        typer.echo(f"No price history for {rows[0][1]} yet.")
        return
    else:
        table = Table("Checked at", "Price", title=f"{rows[0][1]} ({rows[0][0]})")
        for row in rows:
            table.add_row(
                datetime.fromisoformat(row[4]).astimezone().strftime("%Y-%m-%d %H:%M"),
                f"{alerts.format_price(row[2], row[3])}",
            )

        console = Console()
        console.print(table)


@app.callback()
def main() -> None:
    """Track the prices of products you wish to buy."""
    pass


if __name__ == "__main__":
    app()
