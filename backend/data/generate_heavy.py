import json
import random
import datetime
from pathlib import Path

# Paths
BASE_JSON = Path(__file__).parent / "sample_listings.json"
OUTPUT_JSON = Path(__file__).parent / "sample_listings_heavy.json"

# Load base sample data
with BASE_JSON.open("r", encoding="utf-8") as f:
    base_listings = json.load(f)

# Helper pools for random generation
street_names = ["Main", "Oak", "Pine", "Maple", "Cedar", "Elm", "Washington", "Lake", "Hill", "Willow"]
city_pool = ["Springfield", "Fairfax", "Reston", "Vienna", "Manassas", "Chantilly", "Paris", "Lowe", "Rutherford"]
state_pool = ["VA", "WA", "TX", "NY", "AZ"]
zip_pool = ["22150", "22151", "22030", "20190", "22180", "20110", "20151"]
status_choices = ["active", "sold", "pending"]

# Generate 1000 listings
new_listings = []
for i in range(1000):
    base = random.choice(base_listings)
    listing = base.copy()
    listing["id"] = f"H{i+1:04d}"
    listing["address"] = f"{random.randint(1,9999)} {random.choice(street_names)} {random.choice(['St', 'Ave', 'Rd', 'Way'])}"
    listing["city"] = random.choice(city_pool)
    listing["state"] = random.choice(state_pool)
    listing["zip"] = random.choice(zip_pool)
    listing["price"] = random.randint(200000, 800000)
    listing["bedrooms"] = random.randint(1, 5)
    listing["bathrooms"] = random.choice([1, 1.5, 2, 2.5, 3])
    listing["sqft"] = random.randint(800, 3000)
    listing["latitude"] = round(random.uniform(38.0, 39.0), 6)
    listing["longitude"] = round(random.uniform(-77.5, -76.5), 6)
    listing["listedDate"] = datetime.date.today().isoformat()
    listing["status"] = random.choice(status_choices)
    listing["description"] = f"Mock listing {i+1} – a {listing['bedrooms']} BR home with {listing['bathrooms']} baths."
    new_listings.append(listing)

# Write to JSON file
with OUTPUT_JSON.open("w", encoding="utf-8") as f:
    json.dump(new_listings, f, indent=2)

print(f"Generated {len(new_listings)} listings in {OUTPUT_JSON}")
