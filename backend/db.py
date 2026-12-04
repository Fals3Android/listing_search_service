# backend/db.py
import json
import sqlite3
import hashlib
import time
from pathlib import Path
from typing import List, Dict, Any
from models.filter_listings import ListingFilters

# --- Paths -----------------------------------------------------
DB_PATH = Path(__file__).parent / "listing.db"
DATA_PATH = Path(__file__).parent / "data" / "sample_listings_heavy.json"

# Table name
TABLE_NAME = "listings"

TTL_SECONDS = 600

# ----------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------

def get_connection() -> sqlite3.Connection:
    """Return a new sqlite3.Connection.
    The connection uses Row factory for dict‑like access.
    """
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the listings table if it does not exist."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            id TEXT PRIMARY KEY,
            source TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            zip TEXT,
            price REAL,
            bedrooms INTEGER,
            bathrooms REAL,
            sqft INTEGER,
            latitude REAL,
            longitude REAL,
            listedDate TEXT,
            status TEXT,
            description TEXT
        );
        """
    )
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS search_cache (
            params_hash TEXT PRIMARY KEY,
            as_of       REAL NOT NULL,
            total       INTEGER NOT NULL,
            expires_at  REAL NOT NULL
        );
        """
    )
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS search_results (
            params_hash TEXT NOT NULL,
            rank        INTEGER NOT NULL,
            score       INTEGER NOT NULL,
            listing_id  INTEGER NOT NULL,
            PRIMARY KEY (params_hash, rank)
        ) WITHOUT ROWID;
        """
    )
    cur.execute(
        f"""
        CREATE INDEX IF NOT EXISTS idx_cache_expires ON search_cache(expires_at);
        """
    )
    conn.commit()
    conn.close()


def seed_data() -> None:
    """Populate the database from the JSON file if it is empty."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}")
    if cur.fetchone()[0] > 0:
        conn.close()
        return  # already seeded

    with DATA_PATH.open("r", encoding="utf-8") as f:
        listings: List[Dict[str, Any]] = json.load(f)

    insert_sql = (
        f"INSERT INTO {TABLE_NAME} (id, source, address, city, state, zip, price, bedrooms, bathrooms, sqft, latitude, longitude, listedDate, status, description) VALUES ({', '.join(['?'] * 15)})"
    )

    rows = [
        (
            l["id"],
            l["source"],
            l["address"],
            l["city"],
            l["state"],
            l["zip"],
            l["price"],
            l["bedrooms"],
            l["bathrooms"],
            l["sqft"],
            l["latitude"],
            l["longitude"],
            l["listedDate"],
            l["status"],
            l["description"],
        )
        for l in listings
    ]
    cur.executemany(insert_sql, rows)
    conn.commit()
    conn.close()


def fetch_all_listings() -> List[Dict[str, Any]]:
    """Return all listings as a list of dictionaries."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {TABLE_NAME}")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def check_cache(key, now):
    conn = get_connection()
    row = conn.execute(
        "SELECT total FROM search_cache WHERE params_hash=? AND expires_at>?",
        (key, now),
    ).fetchone()
    if row:
        return key, row["total"]


def filter_listings(
    input: ListingFilters
) -> List[Dict[str, Any]]:
    """Return listings filtered by the supplied parameters."""
    conn = get_connection()
    cur = conn.cursor()
    conditions: List[str] = []
    params: List[Any] = []

    if input.address:
        conditions.append("lower(address) LIKE lower(?)")
        params.append(f"%{input.address}%")
    if input.city:
        conditions.append("city = ?")
        params.append(input.city)
    if input.state:
        conditions.append("state = ?")
        params.append(input.state)
    if input.zip:
        conditions.append("zip = ?")
        params.append(input.zip)

    where_clause = " AND ".join(conditions) if conditions else ""

    count_sql = f"SELECT COUNT(*) FROM {TABLE_NAME}"
    if where_clause:
        count_sql += f" WHERE {where_clause}"
    cur.execute(count_sql, tuple(params))
    total = cur.fetchone()[0]


    data_sql = f"SELECT * FROM {TABLE_NAME}"
    if where_clause:
        data_sql += f" WHERE {where_clause}"

    cur.execute(data_sql, tuple(params))
    rows = cur.fetchall()
    conn.close()

    return {
        "total": total,
        "listings": [dict(row) for row in rows]
    }


def cache_key(params: dict) -> str:
    p = {k: v for k, v in params.items() if k not in ("page")}
    if "q" in p: p["q"] = sorted(k.lower() for k in p["q"])
    return hashlib.sha1(json.dumps(p, sort_keys=True).encode()).hexdigest()


def update_cache_results(key, as_of, listings, totals):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM search_results WHERE params_hash=?", (key,))
        conn.execute("DELETE FROM search_cache WHERE params_hash=?", (key,))
        conn.executemany(
            "INSERT INTO search_results VALUES (?,?,?,?)",
            ((key, rank, record.get("score"), record.get("id")) for rank, record in enumerate(listings)),
        )
        conn.execute(
            "INSERT INTO search_cache VALUES (?,?,?,?)",
            (key, as_of, totals, as_of + TTL_SECONDS),
        )


def fetch_page(key: str, page: int, page_size: int):
    conn = get_connection()
    try:
        start = (page - 1) * page_size

        total = conn.execute(
            """
            SELECT COUNT(*)
            FROM search_results r
            JOIN listings l ON l.id = r.listing_id
            WHERE r.params_hash = ? AND r.score > 0
            """,
            (key,),
        ).fetchone()[0]

        rows = conn.execute(
            """
            SELECT l.*, r.score
            FROM search_results r
            JOIN listings l ON l.id = r.listing_id
            WHERE r.params_hash = ? AND r.rank >= ? AND r.rank < ? AND r.score > 0
            ORDER BY r.rank
            """,
            (key, start, start + page_size),
        ).fetchall()

        return {
            "items": [dict(r) for r in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1),
        }
    finally:
        conn.close()


def purge_expired():
    conn = get_connection()
    now = time.time()
    with conn:
        conn.execute(
            """DELETE FROM search_results WHERE params_hash IN
               (SELECT params_hash FROM search_cache WHERE expires_at < ?)""",
            (now,),
        )
        conn.execute("DELETE FROM search_cache WHERE expires_at < ?", (now,))