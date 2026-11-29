from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as get_version

import typer

app = typer.Typer(no_args_is_help=True)


def get_app_version() -> str:
    try:
        return get_version("lowball")
    except PackageNotFoundError:
        return "0.0.0-dev"


@app.command()
def version() -> None:
    """Print the version of lowball."""
    typer.echo(f"lowball {get_app_version()}")


@app.callback()
def main() -> None:
    """Track the prices of products you wish to buy."""
    pass


if __name__ == "__main__":
    app()
