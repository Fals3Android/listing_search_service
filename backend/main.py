import uvicorn

from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Query

# Import the helper functions
from db import init_db, seed_data, filter_listings, fetch_page, purge_expired
from models.filter_listings import ListingParameters
from score import score_listings

# Startup event to ensure DB exists and seeded
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_data()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "OK"}


@app.get("/purge")
async def purge_expired_cache():
    purge_expired()


@app.get("/listings")
async def get_listings(
    input: Annotated[ListingParameters, Query()]
):
    """Return listings filtered and scored by the supplied parameters.""" 
    filtered_listings = filter_listings(input)
    key, _ = score_listings(input, filtered_listings)
    result = fetch_page(key, input.page, 25)
    return {
        "listings": result.get("items"),
        "total": result.get("total")
    }
    


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
