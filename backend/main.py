from fastapi import FastAPI
import json
from pathlib import Path

# Import the helper functions
from db import init_db, seed_data, fetch_all_listings, search_listings

app = FastAPI()

# Startup event to ensure DB exists and seeded
@app.on_event("startup")
async def startup_db():
    init_db()
    seed_data()


@app.get("/health")
async def health():
    return {"status": "OK"}


@app.get("/listings")
async def get_listings(q: str | None = None):
    if q:
        return search_listings(q)
    return fetch_all_listings()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
