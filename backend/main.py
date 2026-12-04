import uvicorn

from typing import Annotated
from fastapi import FastAPI, Query

# Import the helper functions
from db import init_db, seed_data, filter_listings
from models.filter_listings import FilterListings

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
    input: Annotated[FilterListings, Query()]
):
    """Return listings filtered by the supplied parameters.""" 
    return filter_listings(input)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
