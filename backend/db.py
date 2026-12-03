# backend/db.py
import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any

# --- Paths -----------------------------------------------------
DB_PATH = Path(__file__).parent / "listing.db"
DATA_PATH = Path(__file__).parent / "data" / "sample_listings_heavy.json"

# Table name
TABLE_NAME = "listings"

# Constants
PAGE_SIZE = 25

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


def filter_listings(
    min_price: float | None = None,
    max_price: float | None = None,
    min_sqft: float | None = None,
    max_sqft: float | None = None,
    min_bedrooms: int | None = None,
    min_bathrooms: int | None = None,
    city: str | None = None,
    state: str | None = None,
    zip: str | None = None,
    q: str | None = None,
    page: int | None = None,
) -> List[Dict[str, Any]]:
    """Return listings filtered by the supplied parameters.
    All conditions are additive (ANDed together).
    """
    conn = get_connection()
    cur = conn.cursor()
    conditions: List[str] = []
    params: List[Any] = []

    if q:
        conditions.append("lower(description) LIKE lower(?)")
        params.append(f"%{q}%")
    if min_price is not None:
        conditions.append("price >= ?")
        params.append(min_price)
    if max_price is not None:
        conditions.append("price <= ?")
        params.append(max_price)
    if min_sqft is not None:
        conditions.append("sqft >= ?")
        params.append(min_sqft)
    if max_sqft is not None:
        conditions.append("sqft <= ?")
        params.append(max_sqft)
    if min_bedrooms is not None:
        conditions.append("bedrooms >= ?")
        params.append(min_bedrooms)
    if min_bathrooms is not None:
        conditions.append("bathrooms >= ?")
        params.append(min_bathrooms)
    if city:
        conditions.append("city = ?")
        params.append(city)
    if state:
        conditions.append("state = ?")
        params.append(state)
    if zip:
        conditions.append("zip = ?")
        params.append(zip)

    where_clause = " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM {TABLE_NAME}"
    if where_clause:
        sql += f" WHERE {where_clause}"
    
    if page is not None and page > 0:
        offset = (page - 1) * PAGE_SIZE
        sql += f" LIMIT {PAGE_SIZE} OFFSET {offset}"
    

    cur.execute(sql, tuple(params))
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]
