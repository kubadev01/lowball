import os
import sqlite3
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as get_version
from pathlib import Path

import typer

from tracker import db
from tracker.stores import steam
from tracker.stores.base import ProductNotFoundError, Store

app = typer.Typer(no_args_is_help=True)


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
        products = db.list_games(conn)
    finally:
        conn.close()
    if not products:
        typer.echo("No games tracked yet.")
        return
    for app_id, name in products:
        typer.echo(f"{app_id}: {name}")


@app.command()
def add(url: str) -> None:
    """Add the product to tracked products list."""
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

    try:
        db_path = database_path()
        conn = db.connect(db_path)
        db.add_game(conn, app_id, name)
    except sqlite3.IntegrityError:
        typer.echo("The game is already being tracked.", err=True)
        raise typer.Exit(code=1) from None
    finally:
        conn.close()

    typer.echo(f"{name} was added to your list.")


@app.callback()
def main() -> None:
    """Track the prices of products you wish to buy."""
    pass


if __name__ == "__main__":
    app()
