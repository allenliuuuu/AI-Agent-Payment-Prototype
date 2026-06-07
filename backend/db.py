"""
SQLite database initialisation and connection helper.

init_db() is called once at startup. It creates the schema and seeds
data from the JSON files in data/ if the tables are empty.
get_connection() returns a per-call connection with Row factory enabled.
"""
import json
import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).parent / "data" / "agent.db"
_DATA_DIR = Path(__file__).parent / "data"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id   TEXT PRIMARY KEY,
    vendor       TEXT NOT NULL,
    amount       REAL NOT NULL,
    currency     TEXT NOT NULL,
    status       TEXT NOT NULL,
    po_id        TEXT,
    block_reason TEXT
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id    TEXT PRIMARY KEY,
    amount   REAL NOT NULL,
    currency TEXT NOT NULL,
    owner    TEXT NOT NULL,
    status   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS policies (
    block_reason       TEXT PRIMARY KEY,
    policy             TEXT NOT NULL,
    recommended_action TEXT NOT NULL
);
"""


def init_db() -> None:
    conn = sqlite3.connect(_DB_PATH)
    conn.executescript(_SCHEMA)

    _seed_invoices(conn)
    _seed_purchase_orders(conn)
    _seed_policies(conn)

    conn.commit()
    conn.close()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Seed helpers — only insert rows that don't already exist
# ---------------------------------------------------------------------------

def _seed_invoices(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT 1 FROM invoices LIMIT 1").fetchone():
        return
    records = json.loads((_DATA_DIR / "invoices.json").read_text())
    conn.executemany(
        "INSERT INTO invoices VALUES (?,?,?,?,?,?,?)",
        [
            (
                r["invoiceId"].upper(),
                r["vendor"],
                r["amount"],
                r["currency"],
                r["status"],
                r.get("poId"),
                r.get("blockReason"),
            )
            for r in records
        ],
    )


def _seed_purchase_orders(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT 1 FROM purchase_orders LIMIT 1").fetchone():
        return
    records = json.loads((_DATA_DIR / "purchase_orders.json").read_text())
    conn.executemany(
        "INSERT INTO purchase_orders VALUES (?,?,?,?,?)",
        [
            (
                r["poId"].upper(),
                r["amount"],
                r["currency"],
                r["owner"],
                r["status"],
            )
            for r in records
        ],
    )


def _seed_policies(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT 1 FROM policies LIMIT 1").fetchone():
        return
    records = json.loads((_DATA_DIR / "policies.json").read_text())
    conn.executemany(
        "INSERT INTO policies VALUES (?,?,?)",
        [
            (
                r["blockReason"].upper(),
                r["policy"],
                r["recommendedAction"],
            )
            for r in records
        ],
    )
