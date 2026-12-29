import sqlite3
from datetime import datetime
from pathlib import Path

from tracker.models import PriceInfo

SCHEMA = """
    CREATE TABLE IF NOT EXISTS games (
        app_id  TEXT PRIMARY KEY,
        name    TEXT NOT NULL,
        target_price INTEGER
    );

    CREATE TABLE IF NOT EXISTS prices (
        id               INTEGER PRIMARY KEY,
        app_id           TEXT NOT NULL REFERENCES games(app_id),
        checked_at       TEXT NOT NULL,
        final            INTEGER NOT NULL,
        initial          INTEGER NOT NULL,
        discount_percent INTEGER NOT NULL,
        currency         TEXT NOT NULL
    );
"""


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def add_game(conn: sqlite3.Connection, app_id: str, name: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO games (app_id, name) VALUES (?, ?)",
            (app_id, name),
        )


def remove_game(conn: sqlite3.Connection, app_id: str) -> bool:
    """Remove a game and its price history. Return True if the game existed."""
    with conn:
        conn.execute("DELETE FROM prices WHERE app_id = ?", (app_id,))
        result = conn.execute("DELETE FROM games WHERE app_id = ?", (app_id,))
        return result.rowcount > 0


def list_games(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    cursor = conn.execute("SELECT app_id, name FROM games ORDER BY name")
    return cursor.fetchall()


def record_price(
    conn: sqlite3.Connection, app_id: str, price: PriceInfo, checked_at: datetime
) -> None:
    with conn:
        conn.execute(
            """
                INSERT INTO prices 
                (app_id, checked_at, final, initial, discount_percent, currency) 
                VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                app_id,
                checked_at.isoformat(),
                price.final,
                price.initial,
                price.discount_percent,
                price.currency,
            ),
        )


def lowest_price(conn: sqlite3.Connection, app_id: str) -> int | None:
    cursor = conn.execute("SELECT MIN(final) FROM prices WHERE app_id = ?", (app_id,))
    (price,) = cursor.fetchone()
    return price


def latest_price(conn: sqlite3.Connection, app_id: str) -> int | None:
    """Return the latest price or None if no price was found."""
    cursor = conn.execute(
        "SELECT final FROM prices WHERE app_id = ? ORDER BY checked_at DESC LIMIT 1",
        (app_id,),
    )
    try:
        (price,) = cursor.fetchone()
        return price
    except TypeError:
        return None


def set_target_price(conn: sqlite3.Connection, app_id: str, price: int | None) -> bool:
    """Set target_price and return True if set successfully or False if failed."""
    with conn:
        result = conn.execute(
            """
                UPDATE games
                SET target_price = ?
                WHERE app_id = ?
            """,
            (price, app_id),
        )

        return True if result.rowcount else False


def target_price(conn: sqlite3.Connection, app_id: str) -> int | None:
    cursor = conn.execute(
        """SELECT target_price FROM games WHERE app_id = ?""", (app_id,)
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return row[0]


def list_games_overview(
    conn: sqlite3.Connection,
) -> list[tuple[str, str, int | None, int | None]]:
    """Return every tracked game with its target and lowest recorded price."""
    cursor = conn.execute(
        """
            SELECT g.app_id, g.name, g.target_price, MIN(p.final)
            FROM games g
            LEFT JOIN prices p ON p.app_id = g.app_id
            GROUP BY g.app_id, g.name, g.target_price
            ORDER BY g.name;
        """
    )

    return cursor.fetchall()


def price_history(
    conn: sqlite3.Connection, app_id: str, limit: int | None = 3
) -> list[tuple[str, str, int | None, str | None, str | None]]:
    """Return the newest price records of a game, or one empty row
    if it has no prices.
    """

    cursor = conn.execute(
        """
            SELECT g.app_id, g.name, p.final, p.currency, p.checked_at
            FROM games g
            LEFT JOIN prices p ON p.app_id = g.app_id
            WHERE g.app_id = ?
            ORDER BY p.checked_at DESC
            LIMIT ?;
        """,
        (app_id, -1 if limit is None else limit),
    )

    return cursor.fetchall()
