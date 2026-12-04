import sys
import types
from types import SimpleNamespace

import pytest

try:
    import db  # noqa: F401
except ImportError:
    _db = types.ModuleType("db")
    _db.cache_key = lambda p: "stub-key"
    _db.check_cache = lambda k, now: None
    _db.update_cache_results = lambda *a, **k: None
    sys.modules["db"] = _db

import score
from score import (
    MISSING,
    clamp,
    haversine_miles,
    rank_listings,
    score_bathroom,
    score_bedroom,
    score_description,
    score_listings,
    score_location,
    score_price,
    score_sqft,
)


# ---------------------------------------------------------------- helpers

def make_params(**overrides):
    base = dict(
        address="", city="", state="", zip="", status="", q="",
        min_price=None, max_price=None,
        min_sqft=None, max_sqft=None,
        min_bedrooms=None, min_bathrooms=None,
        lat=None, lng=None, radius_miles=None,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


# ------------------------------------------------------------------ clamp

@pytest.mark.parametrize("value, expected", [
    (-0.5, 0.0), (0.0, 0.0), (0.4, 0.4), (1.0, 1.0), (1.7, 1.0),
])
def test_clamp(value, expected):
    assert clamp(value) == expected


# -------------------------------------------------------------- haversine

def test_haversine_same_point_is_zero():
    assert haversine_miles(29.76, -95.37, 29.76, -95.37) == pytest.approx(0.0)


def test_haversine_one_degree_latitude():
    assert haversine_miles(0, 0, 1, 0) == pytest.approx(69.09, rel=0.01)


def test_haversine_is_symmetric():
    a = haversine_miles(29.76, -95.37, 32.78, -96.80)
    b = haversine_miles(32.78, -96.80, 29.76, -95.37)
    assert a == pytest.approx(b)


def test_haversine_houston_to_dallas():
    assert 220 < haversine_miles(29.7604, -95.3698, 32.7767, -96.797) < 230


# ------------------------------------------------------------ score_price

def test_price_none_when_no_price_params():
    assert score_price({}, {"price": 400_000}) is None


@pytest.mark.parametrize("price", [None, 0])
def test_price_missing_listing_price(price):
    assert score_price({"max_price": 500_000}, {"price": price}) == MISSING


def test_price_within_range_is_perfect():
    p = {"min_price": 300_000, "max_price": 500_000}
    assert score_price(p, {"price": 400_000}) == 1.0


def test_price_exactly_at_max_is_perfect():
    assert score_price({"max_price": 500_000}, {"price": 500_000}) == 1.0


def test_price_slightly_over_max_decays():
    # 4% over: 1 - 20_000 / (0.15 * 500_000)
    assert score_price({"max_price": 500_000}, {"price": 520_000}) == pytest.approx(0.7333, abs=1e-3)


@pytest.mark.parametrize("price", [575_000, 600_000, 2_000_000])
def test_price_15_percent_or_more_over_is_zero(price):
    assert score_price({"max_price": 500_000}, {"price": price}) == 0.0


def test_price_under_min_decays_gently():
    # 5% under: 1 - 20_000 / (0.30 * 400_000)
    assert score_price({"min_price": 400_000}, {"price": 380_000}) == pytest.approx(0.8333, abs=1e-3)


def test_price_far_under_min_is_zero():
    assert score_price({"min_price": 400_000}, {"price": 100_000}) == 0.0


def test_price_only_max_set_still_scores():
    # regression: the original code gave every listing 1.0 when only max was set
    assert score_price({"max_price": 500_000}, {"price": 540_000}) < 1.0


def test_price_never_negative_or_above_one():
    for price in (1, 100_000, 500_000, 10_000_000):
        s = score_price({"min_price": 200_000, "max_price": 500_000}, {"price": price})
        assert 0.0 <= s <= 1.0


@pytest.mark.xfail(raises=ZeroDivisionError, reason="max_price=0 passes validation but divides by zero")
def test_price_zero_max_does_not_crash():
    score_price({"max_price": 0}, {"price": 100_000})


# --------------------------------------------------------- score_location

def test_location_none_without_coordinates():
    assert score_location({}, {"latitude": 1, "longitude": 1}) is None
    assert score_location({"lat": 29.7}, {"latitude": 1, "longitude": 1}) is None
    assert score_location({"lng": -95.3}, {"latitude": 1, "longitude": 1}) is None


def test_location_missing_listing_coordinates():
    p = {"lat": 29.7, "lng": -95.3, "radius_miles": 10}
    assert score_location(p, {"latitude": None, "longitude": -95.3}) == MISSING
    assert score_location(p, {"latitude": 29.7, "longitude": None}) == MISSING


def test_location_inside_radius_is_perfect():
    p = {"lat": 29.7604, "lng": -95.3698, "radius_miles": 10}
    assert score_location(p, {"latitude": 29.80, "longitude": -95.37}) == 1.0


def test_location_zero_latitude_is_not_treated_as_missing():
    p = {"lat": 0.0, "lng": 0.0, "radius_miles": 10}
    assert score_location(p, {"latitude": 0.0, "longitude": 0.0}) == 1.0


def test_location_just_outside_radius_decays():
    p = {"lat": 0.0, "lng": 0.0, "radius_miles": 50}
    listing = {"latitude": 1.0, "longitude": 0.0}  # ~69 miles away
    d = haversine_miles(0, 0, 1, 0)
    expected = 1 - (d - 50) / 25
    assert score_location(p, listing) == pytest.approx(expected)
    assert 0 < expected < 1


def test_location_beyond_one_and_half_radius_is_zero():
    p = {"lat": 0.0, "lng": 0.0, "radius_miles": 10}
    assert score_location(p, {"latitude": 1.0, "longitude": 0.0}) == 0.0


def test_location_defaults_radius_to_10_when_missing():
    near = {"latitude": 0.1, "longitude": 0.0}   # ~7 miles
    far = {"latitude": 1.0, "longitude": 0.0}    # ~69 miles
    p = {"lat": 0.0, "lng": 0.0}
    assert score_location(p, near) == 1.0
    assert score_location(p, far) == 0.0


# -------------------------------------------------- bedrooms / bathrooms

def test_bedroom_none_when_not_requested():
    assert score_bedroom({}, {"bedrooms": 3}) is None


def test_bedroom_missing_listing_data():
    assert score_bedroom({"min_bedrooms": 3}, {"bedrooms": None}) == MISSING


@pytest.mark.parametrize("have, expected", [
    (3, 1.0), (4, 1.0), (5, 1.0),   # meeting or exceeding is fine
    (2, 0.4),                        # one short
    (1, 0.0),                        # two short
    (0, 0.0),
])
def test_bedroom_scores(have, expected):
    assert score_bedroom({"min_bedrooms": 3}, {"bedrooms": have}) == pytest.approx(expected)


def test_bathroom_none_when_not_requested():
    assert score_bathroom({}, {"bathrooms": 2}) is None


def test_bathroom_missing_listing_data():
    assert score_bathroom({"min_bathrooms": 2}, {"bathrooms": None}) == MISSING


@pytest.mark.parametrize("have, expected", [
    (2, 1.0), (2.5, 1.0),
    (1.5, 0.8),   # half bath short
    (1, 0.6),     # one full short
    (0, 0.2),
])
def test_bathroom_scores(have, expected):
    assert score_bathroom({"min_bathrooms": 2}, {"bathrooms": have}) == pytest.approx(expected)


def test_bathroom_is_gentler_than_bedroom():
    bed = score_bedroom({"min_bedrooms": 3}, {"bedrooms": 2})
    bath = score_bathroom({"min_bathrooms": 3}, {"bathrooms": 2})
    assert bath > bed


# ------------------------------------------------------------- score_sqft

def test_sqft_none_when_not_requested():
    assert score_sqft({}, {"sqft": 2000}) is None


@pytest.mark.parametrize("sqft", [None, 0])
def test_sqft_missing_listing_data(sqft):
    assert score_sqft({"min_sqft": 1800}, {"sqft": sqft}) == MISSING


@pytest.mark.parametrize("have", [1800, 2500])
def test_sqft_meeting_or_exceeding_is_perfect(have):
    assert score_sqft({"min_sqft": 1800}, {"sqft": have}) == 1.0


def test_sqft_ten_percent_under_is_half():
    assert score_sqft({"min_sqft": 2000}, {"sqft": 1800}) == pytest.approx(0.5)


def test_sqft_twenty_percent_or_more_under_is_zero():
    assert score_sqft({"min_sqft": 2000}, {"sqft": 1000}) == 0.0


@pytest.mark.xfail(raises=ZeroDivisionError, reason="min_sqft=0 passes validation but divides by zero")
def test_sqft_zero_min_does_not_crash():
    score_sqft({"min_sqft": 0}, {"sqft": 1500})


# ------------------------------------------------------ score_description

@pytest.mark.parametrize("q", ["", "   ", None])
def test_description_none_without_query(q):
    assert score_description({"q": q}, {"description": "Nice pool"}) is None


def test_description_all_terms_match():
    assert score_description({"q": "pool garage"}, {"description": "Pool and garage included"}) == 1.0


def test_description_partial_match():
    assert score_description({"q": "pool garage"}, {"description": "Has a pool"}) == pytest.approx(0.5)


def test_description_no_match():
    assert score_description({"q": "pool"}, {"description": "Cozy cottage"}) == 0.0


def test_description_is_case_insensitive():
    assert score_description({"q": "POOL"}, {"description": "private pool"}) == 1.0


def test_description_missing_text_scores_zero():
    assert score_description({"q": "pool"}, {"description": None}) == 0.0
    assert score_description({"q": "pool"}, {}) == 0.0


def test_description_substring_matching_behavior():
    # Documents current behavior: substring, not whole-word. "pool" matches "carpool".
    # If you move to word-boundary matching, flip this assertion.
    assert score_description({"q": "pool"}, {"description": "Near the carpool lane"}) == 1.0


# ---------------------------------------------------------- rank_listings

def test_rank_with_no_params_gives_perfect_scores():
    listings = [{"price": 100}, {"price": 999_999}]
    result = rank_listings({}, listings)
    assert [l["score"] for l in result] == [100, 100]
    assert all(l["score_breakdown"] == {} for l in result)


def test_rank_returns_same_list_and_mutates_in_place():
    listings = [{"price": 400_000}]
    result = rank_listings({"max_price": 500_000}, listings)
    assert result is listings
    assert "score" in listings[0]


def test_rank_empty_list():
    assert rank_listings({"max_price": 500_000}, []) == []


def test_rank_breakdown_only_includes_requested_params():
    listing = {"price": 400_000, "bedrooms": 3, "sqft": 2000}
    rank_listings({"min_price": 350_000, "max_price": 500_000, "min_bedrooms": 3}, [listing])
    assert set(listing["score_breakdown"]) == {"price", "bedroom"}


def test_rank_weighted_average_and_renormalization():
    # price 0.7333 (w=.30) + bedroom 1.0 (w=.15) -> (.22 + .15) / .45 = 0.8222
    listing = {"price": 520_000, "bedrooms": 3}
    rank_listings({"max_price": 500_000, "min_bedrooms": 3}, [listing])
    assert listing["score"] == 82


def test_rank_unrequested_params_do_not_affect_score():
    a = {"price": 400_000, "bedrooms": 1, "sqft": 100, "description": "x"}
    b = {"price": 400_000, "bedrooms": 9, "sqft": 9999, "description": "pool"}
    rank_listings({"max_price": 500_000}, [a, b])
    assert a["score"] == b["score"] == 100


def test_rank_missing_data_uses_missing_constant():
    listing = {}
    rank_listings({"max_price": 500_000}, [listing])
    assert listing["score"] == round(MISSING * 100)


def test_rank_total_miss_scores_zero():
    listing = {"price": 2_000_000, "bedrooms": 0}
    rank_listings({"max_price": 500_000, "min_bedrooms": 4}, [listing])
    assert listing["score"] == 0


def test_rank_better_match_scores_higher():
    good = {"price": 480_000, "bedrooms": 3}
    ok = {"price": 520_000, "bedrooms": 3}
    bad = {"price": 560_000, "bedrooms": 2}
    rank_listings({"max_price": 500_000, "min_bedrooms": 3}, [good, ok, bad])
    assert good["score"] > ok["score"] > bad["score"]


def test_rank_scores_stay_within_bounds():
    listings = [
        {"price": p, "bedrooms": b, "bathrooms": ba, "sqft": s}
        for p in (None, 1, 500_000, 9_000_000)
        for b in (None, 0, 3, 10)
        for ba in (None, 0, 2.5)
        for s in (None, 0, 1500, 9000)
    ]
    params = {"max_price": 500_000, "min_bedrooms": 3, "min_bathrooms": 2, "min_sqft": 1800}
    for l in rank_listings(params, listings):
        assert 0 <= l["score"] <= 100


# ---------------------------------------------------------- score_listings

@pytest.fixture
def cache_spies(monkeypatch):
    calls = {"cache_key": [], "update": []}

    def fake_cache_key(param_dict):
        calls["cache_key"].append(param_dict)
        return "abc123"

    def fake_update(key, as_of, ranked, total):
        calls["update"].append((key, as_of, ranked, total))

    monkeypatch.setattr(score, "cache_key", fake_cache_key)
    monkeypatch.setattr(score, "update_cache_results", fake_update)
    monkeypatch.setattr(score, "check_cache", lambda key, now: None)
    monkeypatch.setattr(score.time, "time", lambda: 1000.0)
    return calls


def test_score_listings_cache_hit_skips_ranking(monkeypatch, cache_spies):
    monkeypatch.setattr(score, "check_cache", lambda key, now: (1000.0, 42))
    monkeypatch.setattr(
        score, "rank_listings",
        lambda *a, **k: pytest.fail("rank_listings should not run on a cache hit"),
    )
    key, total = score_listings(make_params(max_price=500_000), {"listings": []})
    assert (key, total) == ("abc123", 42)
    assert cache_spies["update"] == []


def test_score_listings_miss_sorts_descending_and_writes_cache(cache_spies):
    data = {"listings": [
        {"id": 1, "price": 560_000},   # worst
        {"id": 2, "price": 400_000},   # best
        {"id": 3, "price": 520_000},   # middle
    ]}
    key, total = score_listings(make_params(max_price=500_000), data)

    assert (key, total) == ("abc123", 3)
    assert len(cache_spies["update"]) == 1
    saved_key, as_of, ranked, saved_total = cache_spies["update"][0]
    assert saved_key == "abc123"
    assert as_of == 1000.0
    assert saved_total == 3
    assert [l["id"] for l in ranked] == [2, 3, 1]
    scores = [l["score"] for l in ranked]
    assert scores == sorted(scores, reverse=True)


def test_score_listings_with_no_listings(cache_spies):
    key, total = score_listings(make_params(), {"listings": []})
    assert total == 0
    assert cache_spies["update"][0][3] == 0


def test_score_listings_passes_all_params_to_cache_key(cache_spies):
    params = make_params(
        min_price=1, max_price=2, min_sqft=3, max_sqft=4,
        min_bedrooms=5, min_bathrooms=6, lat=7.0, lng=8.0, radius_miles=9.0, q="pool",
    )
    score_listings(params, {"listings": []})
    pd = cache_spies["cache_key"][0]
    for field in ("min_price", "max_price", "min_sqft", "max_sqft",
                  "min_bedrooms", "min_bathrooms", "lat", "lng", "radius_miles", "q"):
        assert pd[field] == getattr(params, field), f"{field} missing from param_dict"


def test_score_listings_bedroom_param_actually_affects_ranking(cache_spies):
    # Catches the min_bedrooms / min_bedroom key mismatch
    data = {"listings": [{"id": 1, "bedrooms": 1}, {"id": 2, "bedrooms": 4}]}
    score_listings(make_params(min_bedrooms=4), data)
    ranked = cache_spies["update"][0][2]
    assert [l["id"] for l in ranked] == [2, 1]
    assert ranked[0]["score"] > ranked[1]["score"]


def test_score_listings_sqft_param_actually_affects_ranking(cache_spies):
    # Catches min_sqft being dropped from param_dict
    data = {"listings": [{"id": 1, "sqft": 1000}, {"id": 2, "sqft": 2500}]}
    score_listings(make_params(min_sqft=2000), data)
    ranked = cache_spies["update"][0][2]
    assert [l["id"] for l in ranked] == [2, 1]