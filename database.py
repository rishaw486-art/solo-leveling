"""SQLite persistence layer for players and inventory."""
import sqlite3
from contextlib import contextmanager

from game_data import STARTING_STATS

DB_PATH = "ascendant.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                level INTEGER DEFAULT 1,
                xp INTEGER DEFAULT 0,
                gold INTEGER DEFAULT 100,
                str_stat INTEGER DEFAULT 5,
                agi_stat INTEGER DEFAULT 5,
                int_stat INTEGER DEFAULT 5,
                vit_stat INTEGER DEFAULT 5,
                stat_points INTEGER DEFAULT 0,
                weapon TEXT,
                armor TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                user_id INTEGER,
                item_id TEXT,
                quantity INTEGER DEFAULT 1,
                PRIMARY KEY (user_id, item_id)
            )
        """)


def get_player(user_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM players WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def create_player(user_id: int, username: str):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO players (user_id, username, level, xp, gold,
               str_stat, agi_stat, int_stat, vit_stat, stat_points)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id, username,
                STARTING_STATS["level"], STARTING_STATS["xp"], STARTING_STATS["gold"],
                STARTING_STATS["str_stat"], STARTING_STATS["agi_stat"],
                STARTING_STATS["int_stat"], STARTING_STATS["vit_stat"],
                STARTING_STATS["stat_points"],
            ),
        )


def update_player(user_id: int, **fields):
    if not fields:
        return
    columns = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [user_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE players SET {columns} WHERE user_id = ?", values)


def add_item(user_id: int, item_id: str):
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT quantity FROM inventory WHERE user_id = ? AND item_id = ?",
            (user_id, item_id),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE inventory SET quantity = quantity + 1 WHERE user_id = ? AND item_id = ?",
                (user_id, item_id),
            )
        else:
            conn.execute(
                "INSERT INTO inventory (user_id, item_id, quantity) VALUES (?, ?, 1)",
                (user_id, item_id),
            )


def get_inventory(user_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT item_id, quantity FROM inventory WHERE user_id = ?", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_leaderboard(limit: int = 10):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT username, level, xp FROM players ORDER BY level DESC, xp DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
