"""Integration tests: FastAPI endpoints end-to-end."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from bond_engine.main import app

client = TestClient(app)

BOND = {
    "bond_id": "API-TEST",
    "face_value": 100.0,
    "coupon_rate": 0.05,
    "issue_date": "2020-01-15",
    "settlement_date": "2024-07-15",
    "maturity_date": "2030-01-15",
    "coupon_frequency": 2,
    "day_count": "ACT/ACT ISDA",
    "business_day_convention": "Modified Following",
    "calendar": "WeekendsOnly",
    "currency": "USD",
    "bond_type": "FixedRate",
}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_conventions():
    r = client.get("/api/v1/conventions")
    assert r.status_code == 200
    body = r.json()
    assert "ACT/ACT ISDA" in body["day_count"]
    assert "FixedRate" in body["bond_type_supported"]


def test_price_endpoint():
    r = client.post("/api/v1/bonds/price", json={"bond": BOND, "yield": 0.04})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["clean_price"] == pytest.approx(body["dirty_price"] - body["accrued_interest"], abs=1e-8)
    assert body["num_cashflows"] > 0


def test_price_with_curve():
    payload = {
        "bond": BOND,
        "curve": {
            "kind": "zero",
            "points": [
                {"tenor_years": 0.5, "zero_rate": 0.04},
                {"tenor_years": 1, "zero_rate": 0.042},
                {"tenor_years": 5, "zero_rate": 0.045},
                {"tenor_years": 10, "zero_rate": 0.047},
            ],
        },
    }
    r = client.post("/api/v1/bonds/price", json=payload)
    assert r.status_code == 200, r.text


def test_batch_price():
    payload = {"bonds": [BOND, dict(BOND, bond_id="B2")], "yield": 0.045}
    r = client.post("/api/v1/bonds/batch-price", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 2
    assert body["succeeded"] == 2
    assert body["failed"] == 0
    assert body["total"] == 2
    assert body["elapsed_ms"] >= 0
    assert "yield_used" in body["results"][0]


def test_batch_price_partial_failure():
    """A domain-invalid bond (maturity before issue) fails only its own row."""
    bad = dict(BOND, bond_id="BAD", maturity_date="2019-01-01")
    r = client.post("/api/v1/bonds/batch-price", json={"bonds": [BOND, bad], "yield": 0.045})
    assert r.status_code == 200
    body = r.json()
    assert body["succeeded"] == 1
    assert body["failed"] == 1
    assert body["results"][0]["bond_id"] == BOND["bond_id"]
    assert body["errors"][0]["bond_id"] == "BAD"
    assert "maturity" in body["errors"][0]["error"].lower()


def test_batch_price_all_fail():
    bad1 = dict(BOND, bond_id="B1", maturity_date="2019-01-01")
    bad2 = dict(BOND, bond_id="B2", coupon_frequency=3)
    r = client.post("/api/v1/bonds/batch-price", json={"bonds": [bad1, bad2], "yield": 0.045})
    assert r.status_code == 200
    body = r.json()
    assert body["succeeded"] == 0
    assert body["failed"] == 2
    assert len(body["errors"]) == 2


def test_batch_price_schema_invalid_returns_422_with_detail():
    """Pydantic-level failures reject the request; detail must be parseable."""
    bad = dict(BOND, coupon_rate=-0.5)
    r = client.post("/api/v1/bonds/batch-price", json={"bonds": [bad], "yield": 0.045})
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert isinstance(detail, list) and "msg" in detail[0]


def test_cashflows_endpoint():
    r = client.post("/api/v1/bonds/cashflows", json={"bond": BOND})
    assert r.status_code == 200
    body = r.json()
    assert len(body["cashflows"]) > 0
    dates = [c["payment_date"] for c in body["cashflows"]]
    assert dates == sorted(dates)


def test_ytm_endpoint():
    price = client.post("/api/v1/bonds/price", json={"bond": BOND, "yield": 0.05}).json()
    r = client.post(
        "/api/v1/bonds/yield-to-maturity",
        json={"bond": BOND, "clean_price": price["clean_price"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["yield_to_maturity"] == pytest.approx(0.05, abs=1e-6)
    assert body["converged"] is True


def test_risk_endpoint():
    r = client.post("/api/v1/bonds/risk", json={"bond": BOND, "yield": 0.05})
    assert r.status_code == 200
    body = r.json()
    assert body["duration"]["macaulay_duration"] > 0
    assert body["convexity"]["convexity"] > 0
    assert body["dv01"]["dv01_per_bp"] > 0
    assert len(body["sensitivity"]["scenarios"]) > 0


def test_market_curve_endpoint():
    payload = {
        "points": [
            {"tenor_years": 0.5, "zero_rate": 0.04},
            {"tenor_years": 1, "zero_rate": 0.042},
            {"tenor_years": 5, "zero_rate": 0.045},
        ],
        "times": [0.5, 1.0, 3.0],
    }
    r = client.post("/api/v1/market-curves", json=payload)
    assert r.status_code == 200
    assert len(r.json()["discount_factors"]) == 3


def test_elasticity_endpoint():
    payload = {
        "observations": [
            {"price": 100, "quantity": 10},
            {"price": 110, "quantity": 9},
            {"price": 90, "quantity": 11},
            {"price": 105, "quantity": 9.5},
        ],
        "method": "auto",
    }
    r = client.post("/api/v1/analytics/elasticity", json=payload)
    assert r.status_code == 200
    assert r.json()["elasticity"] < 0


def test_invalid_bond_returns_422():
    bad = dict(BOND, face_value=-100)
    r = client.post("/api/v1/bonds/price", json={"bond": bad, "yield": 0.05})
    # pydantic gt=0 rejects first
    assert r.status_code in (422, 400)


def test_missing_yield_returns_422():
    r = client.post("/api/v1/bonds/price", json={"bond": BOND})
    assert r.status_code == 422


def test_unsupported_bond_type_422():
    bad = dict(BOND, bond_type="Callable")
    r = client.post("/api/v1/bonds/price", json={"bond": bad, "yield": 0.05})
    assert r.status_code == 422
