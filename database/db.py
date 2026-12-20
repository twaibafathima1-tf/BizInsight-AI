import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "bizinsight.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            filename TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            total_orders INTEGER NOT NULL,
            total_revenue REAL NOT NULL,
            gross_profit REAL NOT NULL,
            profit_margin REAL NOT NULL,
            summary_text TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    columns = [row["name"] for row in cursor.execute("PRAGMA table_info(reports)").fetchall()]
    if "user_id" not in columns:
        cursor.execute("ALTER TABLE reports ADD COLUMN user_id INTEGER")

    conn.commit()
    conn.close()


# ---------- User helpers ----------

def create_user(name, email, password_hash):
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (name.strip(), email.strip().lower(), password_hash, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_email(email):
    conn = get_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()
    conn.close()
    return dict(user) if user else None


def get_user_by_id(user_id):
    conn = get_connection()
    user = conn.execute(
        "SELECT id, name, email, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    return dict(user) if user else None


# ---------- Report helpers (private per user) ----------

def save_report(filename, kpis, summary_text, user_id=None):
    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO reports
            (user_id, filename, uploaded_at, total_orders, total_revenue, gross_profit, profit_margin, summary_text)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            filename,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            int(kpis["total_orders"]),
            float(kpis["total_revenue"]),
            float(kpis["gross_profit"]),
            float(kpis["profit_margin"]),
            summary_text,
        ),
    )
    conn.commit()
    report_id = cursor.lastrowid
    conn.close()
    return report_id


def get_all_reports(user_id=None):
    conn = get_connection()
    if user_id is not None:
        rows = conn.execute(
            "SELECT * FROM reports WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_report_by_id(report_id, user_id=None):
    conn = get_connection()
    if user_id is not None:
        row = conn.execute(
            "SELECT * FROM reports WHERE id = ? AND user_id = ?",
            (report_id, user_id),
        ).fetchone()
    else:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    return dict(row) if row else None