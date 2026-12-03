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
    min_sqft: float | None = Query(None, alias="minSqft"),
    max_sqft: float | None = Query(None, alias="maxSqft"),
    min_bedrooms: int | None = Query(None, alias="minBedrooms"),
    min_bathrooms: int | None = Query(None, alias="minBathrooms"),
    city: str | None = Query(None),
    state: str | None = Query(None),
    zip: str | None = Query(None),
    page: int | None = Query(None),
    q: str | None = Query(None),
):
    """Return listings filtered by the supplied parameters.
    All conditions are additive (ANDed together)."""
    return filter_listings(
        min_price=min_price,
        max_price=max_price,
        min_sqft=min_sqft,
        max_sqft=max_sqft,
        min_bedrooms=min_bedrooms,
        min_bathrooms=min_bathrooms,
        city=city,
        state=state,
        zip=zip,
        q=q,
        page=page,
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
