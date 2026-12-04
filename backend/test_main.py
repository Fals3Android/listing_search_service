import pytest
from fastapi.testclient import TestClient

import main

# Using TestClient WITHOUT a `with` block means startup events don't run,
# so init_db() and seed_data() never touch a real database.
client = TestClient(main.app)


@pytest.fixture
def spies(monkeypatch):
    """Replace everything main.py imports from db/score with fakes that record their inputs."""
    calls = {"filter": [], "score": [], "page": []}

    def fake_filter(params):
        calls["filter"].append(params)
        return {"listings": []}

    def fake_score(params, data):
        calls["score"].append((params, data))
        return "fake-key", 0

    def fake_fetch_page(key, page, page_size):
        calls["page"].append((key, page, page_size))
        return {"items": [{"id": 1, "score": 90}], "total": 1}

    monkeypatch.setattr(main, "filter_listings", fake_filter)
    monkeypatch.setattr(main, "score_listings", fake_score)
    monkeypatch.setattr(main, "fetch_page", fake_fetch_page)
    return calls


# ---------------------------------------------------------------- health

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "OK"}


# ---------------------------------------------------------- happy paths

def test_no_params_uses_defaults(spies):
    r = client.get("/listings")
    assert r.status_code == 200
    assert r.json() == {"listings": [{"id": 1, "score": 90}], "total": 1}
    assert spies["page"] == [("fake-key", 1, 25)]


def test_params_are_parsed_and_passed_through(spies):
    r = client.get("/listings", params={
        "min_price": 200000, "max_price": 500000,
        "min_bedrooms": 3, "min_bathrooms": 2.5,
        "min_sqft": 1500, "max_sqft": 3000,
        "city": "Houston", "state": "TX", "status": "active", "q": "pool",
    })
    assert r.status_code == 200
    p = spies["filter"][0]
    assert p.min_price == 200000 and p.max_price == 500000
    assert p.min_bedrooms == 3 and p.min_bathrooms == 2.5
    assert p.min_sqft == 1500 and p.max_sqft == 3000
    assert p.city == "Houston" and p.status == "active" and p.q == "pool"


def test_same_params_object_flows_through_pipeline(spies):
    client.get("/listings", params={"max_price": 500000})
    assert spies["score"][0][0] is spies["filter"][0]


def test_page_is_forwarded_to_fetch_page(spies):
    client.get("/listings", params={"page": 3})
    assert spies["page"][0] == ("fake-key", 3, 25)


def test_min_equal_to_max_is_allowed(spies):
    r = client.get("/listings", params={"min_price": 400000, "max_price": 400000})
    assert r.status_code == 200


def test_strings_are_stripped(spies):
    client.get("/listings", params={"city": "  Houston  "})
    assert spies["filter"][0].city == "Houston"


def test_radius_defaults_when_lat_lng_given(spies):
    r = client.get("/listings", params={"lat": 29.76, "lng": -95.37})
    assert r.status_code == 200
    assert spies["filter"][0].radius_miles == 10


def test_explicit_radius_is_kept(spies):
    client.get("/listings", params={"lat": 29.76, "lng": -95.37, "radius_miles": 25})
    assert spies["filter"][0].radius_miles == 25


def test_boundary_coordinates_are_valid(spies):
    r = client.get("/listings", params={"lat": 90, "lng": -180, "radius_miles": 500})
    assert r.status_code == 200


# ----------------------------------------------------- validation errors

INVALID_QUERIES = [
    # negatives
    {"min_price": -1},
    {"max_price": -1},
    {"min_sqft": -1},
    {"max_sqft": -1},
    {"min_bedrooms": -1},
    {"min_bathrooms": -0.5},
    # min/max overlap
    {"min_price": 500000, "max_price": 100000},
    {"min_sqft": 3000, "max_sqft": 1000},
    # paging
    {"page": 0},
    {"page": -2},
    # location
    {"lat": 29.76},                               # lat without lng
    {"lng": -95.37},                              # lng without lat
    {"radius_miles": 10},                         # radius without coordinates
    {"lat": 91, "lng": 0},
    {"lat": -91, "lng": 0},
    {"lat": 0, "lng": 181},
    {"lat": 0, "lng": -181},
    {"lat": 0, "lng": 0, "radius_miles": 0},
    {"lat": 0, "lng": 0, "radius_miles": -5},
    {"lat": 0, "lng": 0, "radius_miles": 501},
    # enums and types
    {"status": "actve"},
    {"min_price": "abc"},
    {"min_bedrooms": "three"},
    {"lat": "north", "lng": "west"},
]


@pytest.mark.parametrize("query", INVALID_QUERIES, ids=lambda q: ",".join(f"{k}={v}" for k, v in q.items()))
def test_invalid_params_return_422(spies, query):
    r = client.get("/listings", params=query)
    assert r.status_code == 422
    # rejected requests must never reach the database or scoring
    assert spies["filter"] == [] and spies["score"] == [] and spies["page"] == []


def test_overlap_error_message_is_readable(spies):
    r = client.get("/listings", params={"min_price": 500000, "max_price": 100000})
    assert r.status_code == 422
    assert "min_price cannot be greater than max_price" in r.text


def test_field_error_points_at_the_field(spies):
    r = client.get("/listings", params={"min_price": -5})
    assert r.status_code == 422
    assert any("min_price" in err["loc"] for err in r.json()["detail"])


@pytest.mark.parametrize("status", ["active", "pending", "sold", ""])
def test_valid_statuses_accepted(spies, status):
    assert client.get("/listings", params={"status": status}).status_code == 200


def test_unknown_query_params_are_ignored(spies):
    # FastAPI's default behavior; flip this if you later forbid extras
    assert client.get("/listings", params={"bogus": "1"}).status_code == 200