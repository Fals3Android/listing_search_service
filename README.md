# Real Estate Listings Search

A listings search app with a FastAPI backend, a React frontend, and a SQLite database. Results are filtered, scored against the user's search parameters, and ranked so the best matches appear first.

## Setup

**Frontend** (from the `frontend` folder):

```bash
npm install
```

**Backend** (from the `backend` folder):

```bash
pip install -r requirements.txt
```

Using a virtual environment (`.venv`) is recommended. Activate it before installing and before running tests.

## Seed data

The backend seeds a SQLite database on startup. To generate a heavier dataset, run the script in the `data` folder:

```bash
cd data
python generate_heavy.py
```

To choose which seed file is used, update this line in `db.py`:

```python
DATA_PATH = Path(__file__).parent / "data" / "sample_listings_heavy.json"
```

Restarting the backend re-seeds the database. **Delete the old `listing.db` first** if you want a fresh seed.

## Running

```bash
# backend
python main.py

# frontend
npm run start
```

The backend listens on port 8080. Interactive API docs are at `http://localhost:8080/docs`.

## Tests

```bash
python -m pytest
```

Activate your `.venv` first so pytest uses the same Python environment as your installed dependencies.

## API

### Health check

```bash
GET /health
```

Returns `{"status": "OK"}`. Use it to confirm the backend is running.

### Purge cache

```bash
GET /purge
```

Clears the cached search rankings so the next search is scored from scratch.

### Search listings

```bash
GET /listings
```

Returns listings filtered, scored, and ranked by the supplied parameters. All parameters are optional.

| Parameter | Type | Notes |
|---|---|---|
| `min_price`, `max_price` | int | Must be >= 0, and min cannot exceed max |
| `min_sqft`, `max_sqft` | int | Must be >= 0, and min cannot exceed max |
| `min_bedrooms` | int | >= 0 |
| `min_bathrooms` | float | >= 0 (half baths allowed, e.g. `2.5`) |
| `lat`, `lng` | float | Must be sent together. `lat` -90 to 90, `lng` -180 to 180 |
| `radius_miles` | float | Requires `lat` and `lng`. Greater than 0, up to 500. Defaults to 10 |
| `address`, `city`, `state`, `zip` | string | Location text filters |
| `q` | string | Keywords matched against the description |
| `status` | string | `active`, `pending`, or `sold` |
| `page` | int | Starts at 1 (default 1) |

Example:

```bash
curl "http://localhost:8080/listings?max_price=500000&min_bedrooms=3&lat=29.76&lng=-95.37&radius_miles=15&q=pool&page=1"
```

Response:

```json
{
  "listings": [
    { "id": 1, "address": "123 Main St", "price": 485000, "score": 92 etc... }
  ],
  "total": 134
}
```

Invalid input returns a `422` with the validation errors.

## How ranking works

Ranking happens in three steps.

1. **Filter.** Hard filters in the SQL query narrow the candidate set.
2. **Score.** Each remaining listing gets a 0-100 relevance score based on only the parameters the user supplied.
3. **Cache and page.** The full ranked list is written to SQLite under a hash of the search params. Pages are range lookups on that cached ranking, so every page comes from the same ordering.

Each category produces a sub-score from 0 to 1. The final score is a weighted average of the sub-scores for the params the user actually searched on. Params the user didn't supply drop out and the remaining weights are renormalized, so an unused field never helps or hurts a listing.

| Category | Weight | Search params | Logic |
|---|---|---|---|
| Price | 0.30 | `min_price`, `max_price` | Full score inside the range. Over `max_price` it decays linearly to 0 at 15% over budget. Under `min_price` it decays more gently, reaching 0 at 30% under. |
| Location | 0.25 | `lat`, `lng`, `radius_miles` | Distance is measured with the Haversine formula. Full score inside the radius, decaying to 0 at 1.5x the radius. The radius defaults to 10 miles. |
| Bedrooms | 0.15 | `min_bedrooms` | Meeting or exceeding the minimum is a full score. Each bedroom short costs 0.6. |
| Square footage | 0.10 | `min_sqft` | Meeting or exceeding the minimum is a full score. Decays linearly to 0 at 20% under. |
| Description | 0.10 | `q` | Fraction of search terms found in the description (case-insensitive substring match). |
| Bathrooms | 0.05 | `min_bathrooms` | Same shape as bedrooms but gentler: 0.4 lost per bathroom short, so a half bath short costs 0.2. |

**Notes**

- **Missing data.** If a listing lacks the data for a requested field (null price, no coordinates, 0 sqft), that field scores a fixed `0.3` rather than 0 or 1.
- **Near misses stay visible.** Soft fields decay gradually instead of disqualifying listings, so a house slightly over budget still appears just below the exact matches.
- **Ties.** Equal scores keep a stable order, so pages don't shuffle between requests.
- **Final score.** `round(weighted average x 100)`. Listings that score 0 are excluded from results.
- **Cache.** A ranking is cached per unique set of search params (pagination params excluded) and expires after a TTL, so results can lag behind listing changes