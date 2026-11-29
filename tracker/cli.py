import os
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as get_version
from pathlib import Path

import typer

from tracker import db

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


@app.callback()
def main() -> None:
    """Track the prices of products you wish to buy."""
    pass


if __name__ == "__main__":
    app()
