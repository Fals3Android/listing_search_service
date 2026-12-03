from fastapi import FastAPI, Query
import uvicorn

# Import the helper functions
from db import init_db, seed_data, filter_listings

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
async def get_listings(
    min_price: float | None = Query(None, alias="minPrice"),
    max_price: float | None = Query(None, alias="maxPrice"),
    min_bedrooms: int | None = Query(None, alias="minBedrooms"),
    city: str | None = Query(None),
    page: int | None = Query(None),
    q: str | None = Query(None),
):
    """Return listings filtered by the supplied parameters.
    All conditions are additive (ANDed together)."""
    return filter_listings(
        min_price=min_price,
        max_price=max_price,
        min_bedrooms=min_bedrooms,
        city=city,
        q=q,
        page=page,
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
