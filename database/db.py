import os
import sqlite3
from datetime import datetime
import config

DB_PATH = os.path.join(config.BASE_DIR, "bizinsight.db")


def get_connection():
    """Open a connection to the SQLite database with dictionary-style rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the reports table if it does not exist yet."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                total_orders INTEGER NOT NULL,
                total_revenue REAL NOT NULL,
                gross_profit REAL NOT NULL,
                profit_margin REAL NOT NULL,
                summary_text TEXT NOT NULL
            )
            """
        )


def save_report(filename, kpis, summary_text):
    """Insert a new upload report record into SQLite."""
    uploaded_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO reports (
                filename, uploaded_at, total_orders,
                total_revenue, gross_profit, profit_margin, summary_text
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                filename,
                uploaded_at,
                kpis["total_orders"],
                kpis["total_revenue"],
                kpis["gross_profit"],
                kpis["profit_margin"],
                summary_text,
            ),
        )


def get_all_reports():
    """Fetch all saved reports, newest first."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]


def get_report_by_id(report_id):
    """Fetch a single report by its ID for downloading."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        return dict(row) if row else None