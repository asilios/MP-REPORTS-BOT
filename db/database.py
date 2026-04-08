import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", "bot.db")


def init_db():
    """Create all tables if they don't exist. Call once at startup."""
    with get_conn() as conn:
        conn.executescript("""
            -- Stores daily sales snapshots per shop
            CREATE TABLE IF NOT EXISTS sales_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                shop_id     TEXT NOT NULL,
                date        TEXT NOT NULL,          -- YYYY-MM-DD
                sku_id      TEXT NOT NULL,
                sku_name    TEXT NOT NULL,
                units_sold  INTEGER DEFAULT 0,
                revenue     REAL DEFAULT 0,
                returns     INTEGER DEFAULT 0,
                UNIQUE(shop_id, date, sku_id)
            );

            -- Tracks which items already got a low-stock alert
            -- so we don't spam the same warning repeatedly
            CREATE TABLE IF NOT EXISTS low_stock_notified (
                shop_id     TEXT NOT NULL,
                sku_id      TEXT NOT NULL,
                notified_at TEXT NOT NULL,
                PRIMARY KEY (shop_id, sku_id)
            );

            -- Tracks which reviews have already been alerted on
            CREATE TABLE IF NOT EXISTS seen_reviews (
                shop_id     TEXT NOT NULL,
                review_id   TEXT NOT NULL,
                PRIMARY KEY (shop_id, review_id)
            );

            -- Current stock snapshot (refreshed every 6 hours)
            CREATE TABLE IF NOT EXISTS stock_levels (
                shop_id     TEXT NOT NULL,
                sku_id      TEXT NOT NULL,
                sku_name    TEXT NOT NULL,
                stock       INTEGER DEFAULT 0,
                updated_at  TEXT NOT NULL,
                PRIMARY KEY (shop_id, sku_id)
            );
        """)


@contextmanager
def get_conn():
    """Context manager — always commits or rolls back cleanly."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
