import time
import math
from typing import Optional

from db import cache_key, check_cache, update_cache_results

LISTING_WEIGHTS = {
    "price": 0.30, "location": 0.25, "bedroom": 0.15,
    "sqft": 0.10, "description": 0.10, "bathroom": 0.05,
}
MISSING = 0.3
EARTH_RADIUS_MI = 3958.8


def score_listings(params, data):
    param_dict = {
        "address": params.address,
        "min_price": params.min_price,
        "max_price": params.max_price,
        "max_sqft": params.max_sqft,
        "min_bedrooms": params.min_bedrooms,
        "min_bathrooms": params.min_bathrooms,
        "city": params.city,
        "state": params.state,
        "city": params.city,
        "zip": params.zip,
        "status": params.status,
        "q": params.q
    }
    key = cache_key(param_dict)
    now = time.time()
    row = check_cache(key, now)
    
    # cache hit
    if row:
        return key, row[1]

    params_to_grade = []
    as_of = now
    
    if len(params_to_grade) == 0:
        update_cache_results(key, as_of, data.get("listings"), data.get("total"))
        return key, data.get("total")

    
    ranked = rank_listings(param_dict, data.get("listings"))
    ranked = sorted(ranked, key=lambda x: x["score"], reverse=True)
    update_cache_results(key, as_of, ranked, len(ranked))
    return key, len(ranked)


def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def score_price(p: dict, listing: dict) -> Optional[float]:
    lo, hi = p.get("min_price"), p.get("max_price")
    if lo is None and hi is None:
        return None
    price = listing.get("price")
    if not price:
        return MISSING

    score = 1.0
    if hi is not None and price > hi:
        score = 1 - (price - hi) / (0.15 * hi)
    elif lo is not None and price < lo:
        score = 1 - (lo - price) / (0.30 * lo)
    return clamp(score)


def haversine_miles(lat1, lng1, lat2, lng2) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(a))


def score_location(p: dict, listing: dict) -> Optional[float]:
    lat, lng = p.get("lat"), p.get("lng")
    if lat is None or lng is None:
        return None
    llat, llng = listing.get("latitude"), listing.get("longitude")
    if llat is None or llng is None:
        return MISSING

    radius = p.get("radius_miles") or 10
    d = haversine_miles(lat, lng, llat, llng)
    if d <= radius:
        return 1.0
    return clamp(1 - (d - radius) / (0.5 * radius))


def score_bedroom(p: dict, listing: dict) -> Optional[float]:
    want = p.get("min_bedroom")
    if want is None:
        return None
    have = listing.get("bedrooms")
    if have is None:
        return MISSING
    return clamp(1 - 0.6 * max(0, want - have))


def score_bathroom(p: dict, listing: dict) -> Optional[float]:
    want = p.get("min_bathroom")
    if want is None:
        return None
    have = listing.get("bathrooms")
    if have is None:
        return MISSING
    return clamp(1 - 0.4 * max(0, want - have))


def score_sqft(p: dict, listing: dict) -> Optional[float]:
    want = p.get("min_sqft")
    if want is None:
        return None
    have = listing.get("sqft")
    if not have:
        return MISSING
    ratio = have / want
    if ratio >= 1:
        return 1.0
    return clamp(1 - (1 - ratio) / 0.2)


def score_description(p: dict, listing: dict) -> Optional[float]:
    q = p.get("q")
    if not q:
        return None
    terms = [t for t in q.lower().split() if t]
    if not terms:
        return None
    text = (listing.get("description") or "").lower()
    return sum(t in text for t in terms) / len(terms)


SCORERS = {
    "price": score_price,
    "location": score_location,
    "bedroom": score_bedroom,
    "sqft": score_sqft,
    "description": score_description,
    "bathroom": score_bathroom,
}


def rank_listings(param_dict: dict, listings: List[dict]) -> list[dict]:
    for listing in listings:
        weighted_sum = 0.0
        weight_total = 0.0
        breakdown = {}

        for name, scorer in SCORERS.items():
            s = scorer(param_dict, listing)
            if s is None:
                continue
            breakdown[name] = round(s, 3)
            weighted_sum += s * LISTING_WEIGHTS[name]
            weight_total += LISTING_WEIGHTS[name]

        relevance = weighted_sum / weight_total if weight_total else 1.0
        listing["score"] = round(relevance * 100)
        listing["score_breakdown"] = breakdown
    return listings
        