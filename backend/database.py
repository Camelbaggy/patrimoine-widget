from datetime import datetime, timezone
from pathlib import Path
import sqlite3

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "pea_positions.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                isin TEXT UNIQUE NOT NULL,
                ticker TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                quantity REAL NOT NULL,
                pru REAL NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cash (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                amount_eur REAL NOT NULL DEFAULT 0.0,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO cash (id, amount_eur, updated_at) VALUES (1, 0.0, ?)",
            (_utc_now(),),
        )


def upsert_position(
    db_path: Path,
    isin: str,
    ticker: str,
    name: str,
    quantity: float,
    pru: float,
) -> None:
    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO positions (isin, ticker, name, quantity, pru, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(isin) DO UPDATE SET
                ticker = excluded.ticker,
                name = excluded.name,
                quantity = excluded.quantity,
                pru = excluded.pru,
                updated_at = excluded.updated_at
            """,
            (isin.strip().upper(), ticker.strip().upper(), name.strip(), quantity, pru, now),
        )


def delete_position(db_path: Path, identifier: str) -> bool:
    key = identifier.strip().upper()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM positions WHERE isin = ? OR ticker = ?",
            (key, key),
        )
        return cur.rowcount > 0


def list_positions(db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT isin, ticker, name, quantity, pru, updated_at FROM positions ORDER BY ticker"
        ).fetchall()
        return [dict(row) for row in rows]


def set_cash(db_path: Path, amount_eur: float) -> None:
    now = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO cash (id, amount_eur, updated_at)
            VALUES (1, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                amount_eur = excluded.amount_eur,
                updated_at = excluded.updated_at
            """,
            (amount_eur, now),
        )


def get_cash(db_path: Path = DEFAULT_DB_PATH) -> float:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT amount_eur FROM cash WHERE id = 1").fetchone()
        return float(row["amount_eur"]) if row else 0.0
