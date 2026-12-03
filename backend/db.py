import json
import sqlite3
from pathlib import Path
from typing import List, Dict

# Path to the SQLite database file
DB_PATH = Path(__file__).parent / "listing.db"

# Path to the sample JSON data
DATA_PATH = Path(__file__).parent / "data" / "sample_listings.json"

# Table name
TABLE_NAME = "listings"


def get_connection():
    """Return a new sqlite3.Connection to the database.
    The connection uses row factory so we can get dict-like rows.
    """
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the listings table if it doesn't exist."""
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


def seed_data():
    """Insert sample listings into the database if the table is empty.
    The function is idempotent: it only inserts if the table has zero rows.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}")
    count = cur.fetchone()[0]
    if count > 0:
        conn.close()
        return  # already seeded

    with DATA_PATH.open("r", encoding="utf-8") as f:
        listings: List[Dict] = json.load(f)

    # Build an insert statement with placeholders
    # Build an insert statement with placeholders for all columns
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


def fetch_all_listings() -> List[Dict]:
    """Return all listings as a list of dicts."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {TABLE_NAME}")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def search_listings(query: str) -> List[Dict]:
    """Return listings whose description contains *query* (case‑insensitive)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"SELECT * FROM {TABLE_NAME} WHERE lower(description) LIKE lower(?)",
        (f"%{query}%",),
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

