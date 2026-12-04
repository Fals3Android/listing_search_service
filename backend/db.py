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
    input: FilterListings
) -> List[Dict[str, Any]]:
    """Return listings filtered by the supplied parameters."""
    conn = get_connection()
    cur = conn.cursor()
    conditions: List[str] = []
    params: List[Any] = []

    if input.address:
        conditions.append("lower(address) LIKE lower(?)")
        params.append(f"%{input.address}%")
    if input.q:
        conditions.append("lower(description) LIKE lower(?)")
        params.append(f"%{input.q}%")
    if input.min_price is not None:
        conditions.append("price >= ?")
        params.append(input.min_price)
    if input.max_price is not None:
        conditions.append("price <= ?")
        params.append(input.max_price)
    if input.min_sqft is not None:
        conditions.append("sqft >= ?")
        params.append(input.min_sqft)
    if input.max_sqft is not None:
        conditions.append("sqft <= ?")
        params.append(input.max_sqft)
    if input.min_bedrooms is not None:
        conditions.append("bedrooms >= ?")
        params.append(input.min_bedrooms)
    if input.min_bathrooms is not None:
        conditions.append("bathrooms >= ?")
        params.append(input.min_bathrooms)
    if input.city:
        conditions.append("city = ?")
        params.append(input.city)
    if input.state:
        conditions.append("state = ?")
        params.append(input.state)
    if input.zip:
        conditions.append("zip = ?")
        params.append(input.zip)
    if input.status:
        conditions.append("status = ?")
        params.append(input.status)

    where_clause = " AND ".join(conditions) if conditions else ""

    count_sql = f"SELECT COUNT(*) FROM {TABLE_NAME}"
    if where_clause:
        count_sql += f" WHERE {where_clause}"
    cur.execute(count_sql, tuple(params))
    total = cur.fetchone()[0]


    data_sql = f"SELECT * FROM {TABLE_NAME}"
    if where_clause:
        data_sql += f" WHERE {where_clause}"
    if input.page is not None and input.page > 0:
        offset = (input.page - 1) * PAGE_SIZE
        data_sql += f" LIMIT {PAGE_SIZE} OFFSET {offset}"

    cur.execute(data_sql, tuple(params))
    rows = cur.fetchall()
    conn.close()

    return {
        "total": total,
        "listings": [dict(row) for row in rows]
    }
