import sqlite3
from datetime import UTC, datetime
from importlib.metadata import version as get_version

import pytest
import typer
from typer.testing import CliRunner

from tracker import alerts, cli, db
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


def seed_five_prices(conn: sqlite3.Connection):
    db.add_game(conn, "1527950", "Wartales")
    db.record_price(
        conn,
        "1527950",
        PriceInfo(19900, 19900, 0, "PLN"),
        datetime(2026, 11, 22, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1527950",
        PriceInfo(18900, 18900, 0, "PLN"),
        datetime(2026, 11, 23, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1527950",
        PriceInfo(18200, 18200, 0, "PLN"),
        datetime(2026, 11, 24, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1527950",
        PriceInfo(18600, 18600, 0, "PLN"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1527950",
        PriceInfo(16600, 16600, 0, "PLN"),
        datetime(2026, 11, 26, tzinfo=UTC),
    )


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
    monkeypatch.setenv("COLUMNS", "200")
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.add_game(conn, "3259780", "FINAL FANTASY RESONANCE")

    db.record_price(
        conn, "3058630", PRICES["3058630"], datetime(2026, 12, 12, tzinfo=UTC)
    )

    db.record_price(
        conn, "3259780", PRICES["3259780"], datetime(2026, 12, 12, tzinfo=UTC)
    )

    db.set_target_price(conn, "3058630", 12990)

    conn.close()

    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "App ID" in result.stdout
    assert "Name" in result.stdout
    assert "Target" in result.stdout
    assert "Lowest Price" in result.stdout
    assert "3058630" in result.stdout
    assert "3259780" in result.stdout
    assert "Assetto Corsa EVO" in result.stdout
    assert "FINAL FANTASY RESONANCE" in result.stdout
    assert "111.20" in result.stdout
    assert "199.00" in result.stdout
    assert "129.90" in result.stdout


def test_list_shows_dash_for_missing_values(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert "3058630" in result.stdout
    assert "Assetto Corsa EVO" in result.stdout
    assert "–" in result.stdout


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

    assert result.exit_code == 1
    assert lowest_price == 11120
    assert "Assetto Corsa EVO" in result.stdout


def test_target_sets_price(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    result = runner.invoke(app, ["target", "3058630", "129.99"])

    conn = db.connect(tmp_path / "test.db")
    target_price = db.target_price(conn, "3058630")
    conn.close()

    assert result.exit_code == 0
    assert target_price == 12999


def test_target_clear_removes_price(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.set_target_price(conn, "3058630", 9999)
    conn.close()

    result = runner.invoke(app, ["target", "3058630", "--clear"])

    conn = db.connect(tmp_path / "test.db")
    target_price = db.target_price(conn, "3058630")
    conn.close()

    assert result.exit_code == 0
    assert target_price is None


def test_target_unknown_game(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    result = runner.invoke(app, ["target", "3058630", "129.99"])

    assert result.exit_code == 1
    assert "Product 3058630 was not found" in result.stderr


def test_target_invalid_price(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    result = runner.invoke(app, ["target", "3058630", "abc"])

    assert result.exit_code == 2
    assert "Invalid price" in result.stderr


def test_target_requires_price_or_clear(monkeypatch, tmp_path):
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    result_1 = runner.invoke(app, ["target", "3058630"])
    result_2 = runner.invoke(app, ["target", "3058630", "129.99", "--clear"])

    assert result_1.exit_code == 2
    assert result_2.exit_code == 2
    assert "Provide a target price" in result_1.output
    assert "cannot be used together" in result_2.output


def test_target_warns_when_already_below(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.record_price(
        conn, "3058630", PRICES["3058630"], datetime(2026, 12, 12, tzinfo=UTC)
    )
    conn.close()

    result = runner.invoke(app, ["target", "3058630", "129.99"])

    conn = db.connect(tmp_path / "test.db")
    target_price = db.target_price(conn, "3058630")
    conn.close()

    assert result.exit_code == 0
    assert "The product price is already below or equal to the target" in result.stdout
    assert target_price == 12999


def test_remove_deletes_game(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    result = runner.invoke(app, ["remove", "3058630"])

    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()

    assert result.exit_code == 0
    assert "Assetto Corsa EVO" in result.stdout
    assert len(games) == 0


def test_remove_unknown_game(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    result = runner.invoke(app, ["remove", "9999999"])

    assert result.exit_code == 1
    assert "not found" in result.stderr


def test_remove_does_not_affect_other_games(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.add_game(conn, "1527950", "Wartales")
    conn.close()

    runner.invoke(app, ["remove", "3058630"])

    conn = db.connect(tmp_path / "test.db")
    games = db.list_games(conn)
    conn.close()

    assert games == [("1527950", "Wartales")]


def test_history_unknown_game_fails(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    result = runner.invoke(app, ["history", "1527950"])
    assert result.exit_code == 1
    assert "was not found" in result.stderr


def test_history_game_without_prices(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1527950", "Wartales")
    conn.close()

    result = runner.invoke(app, ["history", "1527950"])
    assert result.exit_code == 0
    assert "No price history" in result.stdout


def test_history_shows_three_newest_by_default(monkeypatch, tmp_path):
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    conn = db.connect(tmp_path / "test.db")
    seed_five_prices(conn)
    conn.close()

    result = runner.invoke(app, ["history", "1527950"])
    assert result.exit_code == 0
    assert "Wartales" in result.stdout
    assert alerts.format_price(16600, "PLN") in result.stdout
    assert alerts.format_price(18600, "PLN") in result.stdout
    assert alerts.format_price(18200, "PLN") in result.stdout
    assert alerts.format_price(18900, "PLN") not in result.stdout
    assert alerts.format_price(19900, "PLN") not in result.stdout


def test_history_all_shows_every_price(monkeypatch, tmp_path):
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    conn = db.connect(tmp_path / "test.db")
    seed_five_prices(conn)
    conn.close()
    result = runner.invoke(app, ["history", "1527950", "--all"])
    assert result.exit_code == 0
    assert "Wartales" in result.stdout
    assert alerts.format_price(16600, "PLN") in result.stdout
    assert alerts.format_price(18600, "PLN") in result.stdout
    assert alerts.format_price(18200, "PLN") in result.stdout
    assert alerts.format_price(18900, "PLN") in result.stdout
    assert alerts.format_price(19900, "PLN") in result.stdout


def test_list_uses_configured_currency(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOWBALL_CC", "us")
    monkeypatch.setenv("COLUMNS", "200")

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.set_target_price(conn, "3058630", 12990)
    db.record_price(
        conn, "3058630", PRICES["3058630"], datetime(2026, 12, 12, tzinfo=UTC)
    )
    conn.close()

    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "USD" in result.stdout


def test_add_displays_target_in_configured_currency(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOWBALL_CC", "us")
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
    assert result.exit_code == 0
    assert "49.99 USD" in result.stdout


def test_target_displays_configured_currency(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOWBALL_CC", "us")
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    result = runner.invoke(app, ["target", "3058630", "129.99"])
    assert result.exit_code == 0
    assert "129.99 USD" in result.stdout


# --- watch command ---


def test_watch_loops_and_sleeps(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    monkeypatch.setattr(cli, "utc_now", lambda: datetime(2026, 12, 11, tzinfo=UTC))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    sleep_args = []

    def fake_sleep(seconds):
        sleep_args.append(seconds)
        raise KeyboardInterrupt

    monkeypatch.setattr("tracker.cli.time.sleep", fake_sleep)

    result = runner.invoke(app, ["watch"])
    assert sleep_args == [3600]
    assert (
        "Assetto Corsa EVO" in result.stdout or "None of the tracked" in result.stdout
    )


def test_watch_custom_interval(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(cli, "get_store", lambda: FakeStore())
    monkeypatch.setattr(cli, "utc_now", lambda: datetime(2026, 12, 11, tzinfo=UTC))

    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    conn.close()

    sleep_args = []

    def fake_sleep(seconds):
        sleep_args.append(seconds)
        raise KeyboardInterrupt

    monkeypatch.setattr("tracker.cli.time.sleep", fake_sleep)

    runner.invoke(app, ["watch", "--interval", "120"])
    assert sleep_args == [120]


def test_watch_empty_list(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(
        cli, "get_store", lambda: pytest.fail("store must not be called")
    )

    result = runner.invoke(app, ["watch"])
    assert result.exit_code == 0
    assert "The tracked games list is empty" in result.stdout


def test_watch_invalid_interval(monkeypatch, tmp_path):
    monkeypatch.setenv("LOWBALL_DB", str(tmp_path / "test.db"))

    result = runner.invoke(app, ["watch", "--interval", "0"])
    assert result.exit_code != 0

    result = runner.invoke(app, ["watch", "--interval", "-5"])
    assert result.exit_code != 0
