import sqlite3
from datetime import UTC, datetime

import pytest

from tracker import db
from tracker.models import PriceInfo


def test_added_game_is_listed(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1091500", "Cyberpunk 2077")
    games = db.list_games(conn)
    assert games == [("1091500", "Cyberpunk 2077")]


def test_adding_same_game_twice_raises(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1091500", "Cyberpunk 2077")

    with pytest.raises(sqlite3.IntegrityError):
        db.add_game(conn, "1091500", "Cyberpunk 2077")


def test_lowest_price_returns_minimum(tmp_path):
    conn = db.connect(tmp_path / "test.db")

    db.add_game(conn, "100", "Cyberpunk 2077")

    db.record_price(
        conn,
        "100",
        PriceInfo(final=120, initial=120, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )

    db.record_price(
        conn,
        "100",
        PriceInfo(final=90, initial=90, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )

    db.record_price(
        conn,
        "100",
        PriceInfo(final=140, initial=140, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )

    minimum_price = db.lowest_price(conn, "100")
    assert minimum_price == 90


def test_lowest_price_is_none_without_records(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    minimum_price = db.lowest_price(conn, "101")
    assert minimum_price is None


def test_raises_for_unknown_game_price(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    with pytest.raises(sqlite3.IntegrityError):
        db.record_price(
            conn,
            "100",
            PriceInfo(final=140, initial=140, discount_percent=0, currency="USD"),
            datetime(2026, 11, 25, tzinfo=UTC),
        )


def test_set_target_price(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "001", "example1")
    db.set_target_price(conn, "001", 9999)
    target_price = db.target_price(conn, "001")
    assert target_price == 9999


def test_game_without_target_price_target_price_is_none(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "001", "example1")
    target_price = db.target_price(conn, "001")
    assert target_price is None


def test_list_games_overview_empty_db(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    result = db.list_games_overview(conn)
    assert result == []


def test_list_games_overview_game_without_data(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    result = db.list_games_overview(conn)
    assert result == [("3058630", "Assetto Corsa EVO", None, None)]


def test_list_games_overview_returns_target_and_lowest(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.set_target_price(conn, "3058630", 12000)

    db.record_price(
        conn,
        "3058630",
        PriceInfo(final=11120, initial=11120, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "3058630",
        PriceInfo(final=13990, initial=13990, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )

    result = db.list_games_overview(conn)
    assert len(result) == 1
    assert result[0][2] == 12000
    assert result[0][3] == 11120


def test_list_games_overview_one_row_per_game(tmp_path):
    conn = db.connect(tmp_path / "test.db")

    db.add_game(conn, "3259780", "FINAL FANTASY RESONANCE")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.record_price(
        conn,
        "3058630",
        PriceInfo(final=13900, initial=13900, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "3058630",
        PriceInfo(final=11120, initial=11120, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )

    result = db.list_games_overview(conn)
    by_id = {row[0]: row for row in result}

    assert len(result) == 2
    assert by_id["3259780"][3] is None
    assert by_id["3058630"][3] == 11120


def test_set_target_price_unknown_game_returns_false(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    result = db.set_target_price(conn, "3058630", 12000)
    assert result is False


def test_set_target_price_existing_game_returns_true(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1527950", "Wartales")
    result = db.set_target_price(conn, "1527950", 12000)
    assert result is True


def test_latest_price_is_none_without_records(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1527950", "Wartales")
    result = db.latest_price(conn, "1527950")
    assert result is None


def test_latest_price_returns_most_recent(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1527950", "Wartales")
    db.record_price(
        conn,
        "1527950",
        PriceInfo(final=4999, initial=4999, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1527950",
        PriceInfo(final=5999, initial=5999, discount_percent=0, currency="USD"),
        datetime(2026, 11, 27, tzinfo=UTC),
    )
    result = db.latest_price(conn, "1527950")
    assert result == 5999


def test_price_history_unknown_game_returns_empty_list(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    history = db.price_history(conn, "1527950")
    assert history == []


def test_price_history_game_without_prices(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1527950", "Wartales")
    history = db.price_history(conn, "1527950")
    assert history == [("1527950", "Wartales", None, None, None)]


def test_price_history_returns_three_newest_by_default(tmp_path):
    conn = db.connect(tmp_path / "test.db")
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
    history = db.price_history(conn, "1527950")
    assert history == [
        (
            "1527950",
            "Wartales",
            16600,
            "PLN",
            datetime(2026, 11, 26, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            18600,
            "PLN",
            datetime(2026, 11, 25, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            18200,
            "PLN",
            datetime(2026, 11, 24, tzinfo=UTC).isoformat(),
        ),
    ]


def test_price_history_without_limit_returns_all(tmp_path):
    conn = db.connect(tmp_path / "test.db")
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
    history = db.price_history(conn, "1527950", None)
    assert history == [
        (
            "1527950",
            "Wartales",
            16600,
            "PLN",
            datetime(2026, 11, 26, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            18600,
            "PLN",
            datetime(2026, 11, 25, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            18200,
            "PLN",
            datetime(2026, 11, 24, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            18900,
            "PLN",
            datetime(2026, 11, 23, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            19900,
            "PLN",
            datetime(2026, 11, 22, tzinfo=UTC).isoformat(),
        ),
    ]


def test_price_history_only_returns_given_game(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1527950", "Wartales")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.record_price(
        conn,
        "3058630",
        PriceInfo(4999, 4999, 0, "PLN"),
        datetime(2026, 11, 22, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "3058630",
        PriceInfo(13000, 13000, 0, "PLN"),
        datetime(2026, 11, 23, tzinfo=UTC),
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
    history = db.price_history(conn, "1527950")
    assert history == [
        (
            "1527950",
            "Wartales",
            16600,
            "PLN",
            datetime(2026, 11, 26, tzinfo=UTC).isoformat(),
        ),
        (
            "1527950",
            "Wartales",
            18600,
            "PLN",
            datetime(2026, 11, 25, tzinfo=UTC).isoformat(),
        ),
    ]


def test_remove_game_deletes_game(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1091500", "Cyberpunk 2077")
    db.remove_game(conn, "1091500")
    assert db.list_games(conn) == []


def test_remove_game_deletes_associated_prices(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1091500", "Cyberpunk 2077")
    db.record_price(
        conn,
        "1091500",
        PriceInfo(final=5999, initial=5999, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1091500",
        PriceInfo(final=4999, initial=4999, discount_percent=0, currency="USD"),
        datetime(2026, 11, 26, tzinfo=UTC),
    )
    db.remove_game(conn, "1091500")
    assert db.lowest_price(conn, "1091500") is None


def test_remove_game_unknown_returns_false(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    result = db.remove_game(conn, "9999999")
    assert result is False


def test_remove_game_existing_returns_true(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1091500", "Cyberpunk 2077")
    result = db.remove_game(conn, "1091500")
    assert result is True


def test_remove_game_does_not_affect_other_games(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "1091500", "Cyberpunk 2077")
    db.add_game(conn, "1527950", "Wartales")
    db.record_price(
        conn,
        "1091500",
        PriceInfo(final=5999, initial=5999, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.record_price(
        conn,
        "1527950",
        PriceInfo(final=4999, initial=4999, discount_percent=0, currency="USD"),
        datetime(2026, 11, 25, tzinfo=UTC),
    )
    db.remove_game(conn, "1091500")
    assert db.list_games(conn) == [("1527950", "Wartales")]
    assert db.lowest_price(conn, "1527950") == 4999


def test_price_history_row_shape(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    db.add_game(conn, "3058630", "Assetto Corsa EVO")
    db.record_price(
        conn,
        "3058630",
        PriceInfo(4999, 4999, 0, "PLN"),
        datetime(2026, 11, 22, tzinfo=UTC),
    )
    history = db.price_history(conn, "3058630")
    assert history == [
        (
            "3058630",
            "Assetto Corsa EVO",
            4999,
            "PLN",
            datetime(2026, 11, 22, tzinfo=UTC).isoformat(),
        )
    ]
