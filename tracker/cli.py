import os
import sqlite3
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as get_version
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from tracker import alerts, checker, db, price
from tracker.stores import steam
from tracker.stores.base import ProductNotFoundError, Store

app = typer.Typer(no_args_is_help=True)

MISSING = "–"


def get_app_version() -> str:
    try:
        return get_version("lowball")
    except PackageNotFoundError:
        return "0.0.0-dev"


def database_path() -> Path:
    env_db = os.environ.get("LOWBALL_DB")
    if env_db:
        return Path(env_db).expanduser()

    app_dir = Path(typer.get_app_dir("lowball"))
    final_path = app_dir / "lowball.db"
    final_path.parent.mkdir(parents=True, exist_ok=True)
    return final_path


def get_store() -> Store:
    """Return the store the CLI fetches products from."""
    return steam.SteamStore()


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
            alerts.format_price(target, "PLN") if target is not None else MISSING,
            alerts.format_price(lowest_price, "PLN")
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
        announcement += (
            f" with target price {alerts.format_price(target_amount, 'PLN')}."
        )
    else:
        announcement += "."

    typer.echo(announcement)


@app.command()
def check() -> None:
    """Check the prices of the products in your tracked products list."""
    db_path = database_path()
    conn = db.connect(db_path)

    try:
        products = db.list_games(conn)
        if not products:
            typer.echo("The tracked games list is empty.")
            return
        result = checker.check_prices(conn, get_store(), utc_now())
    finally:
        conn.close()

    names = dict(products)
    alerts_list = alerts.build_alerts(names, result)
    if not alerts_list:
        typer.echo("None of the tracked products have become cheaper.")
    else:
        for alert in alerts_list:
            typer.echo(alert)


@app.callback()
def main() -> None:
    """Track the prices of products you wish to buy."""
    pass


if __name__ == "__main__":
    app()
