from fastapi import FastAPI
import json
from pathlib import Path

app = FastAPI()

@app.get("/health")
async def health():
    return {"status": "OK"}

@app.get("/listings")
async def get_listings():
    data_path = Path(__file__).parent / "data" / "sample_listings.json"
    with data_path.open("r", encoding="utf-8") as f:
        listings = json.load(f)
    return listings

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
