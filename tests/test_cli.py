from datetime import UTC, datetime
from importlib.metadata import version as get_version

import pytest
import typer
from typer.testing import CliRunner

from tracker import cli, db
from tracker.cli import app, database_path
from tracker.models import PriceInfo
from tracker.stores.base import ProductNotFoundError, Store

runner = CliRunner()

PRICES = {
    "3058630": PriceInfo(
        final=11120, initial=13900, discount_percent=20, currency="PLN"
    ),
    "3259780": PriceInfo(
        final=19900, initial=19900, discount_percent=0, currency="PLN"
    ),
}

NAMES = {"3058630": "Assetto Corsa EVO", "3259780": "FINAL FANTASY RESONANCE"}


class FakeStore(Store):
    def fetch_price(self, product_id: str) -> PriceInfo | None:
        try:
            return PRICES[product_id]
        except KeyError:
            raise ProductNotFoundError(product_id) from None

    def fetch_name(self, product_id: str) -> str:
        try:
            return NAMES[product_id]
        except KeyError:
            raise ProductNotFoundError(product_id) from None


def test_version_prints_package_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "lowball" in result.stdout
    assert get_version("lowball") in result.stdout


def test_help_lists_version_command():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "version" in result.stdout


def test_database_path_uses_env_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    result = database_path()
    assert result == tmp_path / "test.db"


def test_list_without_games(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert result.stdout == "No games tracked yet.\n"


def test_list_shows_tracked_games(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "001", "example1")
    db.add_game(conn, "002", "example2")
    conn.close()
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "001" in result.stdout
    assert "002" in result.stdout
    assert "example1" in result.stdout
    assert "example2" in result.stdout


def test_database_path_defaults_to_app_dir(monkeypatch, tmp_path):
    monkeypatch.delenv("LOWBALL_DB", raising=False)
    monkeypatch.setattr(typer, "get_app_dir", lambda _: tmp_path)
    result = database_path()
    assert result == tmp_path / "lowball.db"


def test_add_saves_game(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    result = runner.invoke(
        app, ["add", "https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO/"]
    )
    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()
    assert result.exit_code == 0
    assert "Assetto Corsa EVO" in result.stdout
    assert ("3058630", "Assetto Corsa EVO") in games


def test_add_rejects_unsupported_url(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    result = runner.invoke(app, ["add", "https://www.gog.com/..."])
    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()
    assert result.exit_code == 1
    assert "The store is not currently supported" in result.output
    assert len(games) == 0


def test_add_unknown_game(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    result = runner.invoke(app, ["add", "https://store.steampowered.com/app/999"])
    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()
    assert result.exit_code == 1
    assert "Game not found." in result.output
    assert len(games) == 0


def test_add_same_game_twice(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    runner.invoke(
        app, ["add", "https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO/"]
    )
    result = runner.invoke(
        app, ["add", "https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO/"]
    )
    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()
    assert result.exit_code == 1
    assert "The game is already being tracked." in result.output
    assert len(games) == 1


def test_add_with_target_saves_target(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    result = runner.invoke(
        app,
        [
            "add",
            "https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO/",
            "--target",
            "49.99",
        ],
    )
    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    price = db.target_price(conn, "3058630")
    conn.close()
    assert result.exit_code == 0
    assert ("3058630", "Assetto Corsa EVO") in games
    assert price == 4999


def test_add_with_invalid_target(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )
    result = runner.invoke(
        app,
        [
            "add",
            "https://store.steampowered.com/app/3058630/Assetto_Corsa_EVO/",
            "--target",
            "abc",
        ],
    )
    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()
    assert result.exit_code == 2
    assert "Invalid price" in result.output
    assert len(games) == 0


def test_check_without_games(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )
    result = runner.invoke(app, ["check"])
    assert result.exit_code == 0
    assert "The tracked games list is empty" in result.stdout


def test_check_without_alerts(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    monkeypatch.setattr(cli, "utc_now", lambda: datetime(2026, 12, 11, tzinfo=UTC))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    result = runner.invoke(app, ["check"])

    conn = db.connect(tmp_path / "test.db")
    lowest_price = db.lowest_price(conn, "3058630")
    conn.close()

    assert result.exit_code == 0
    assert lowest_price == 11120
    assert "None of the tracked products have become cheaper" in result.stdout


def test_check_reports_price_below_target(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    monkeypatch.setattr(cli, "utc_now", lambda: datetime(2026, 12, 11, tzinfo=UTC))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.set_target_price(conn, "3058630", 12000)
    conn.close()

    result = runner.invoke(app, ["check"])

    conn = db.connect(tmp_path / "test.db")
    lowest_price = db.lowest_price(conn, "3058630")
    conn.close()

    assert result.exit_code == 0
    assert lowest_price == 11120
    assert "Assetto Corsa EVO" in result.stdout
