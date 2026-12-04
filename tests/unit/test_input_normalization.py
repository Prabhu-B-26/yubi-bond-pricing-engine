"""Tests for day-count aliases and coupon-rate unit normalization.

Covers the input-normalization layer shared by the REST API and the
CSV/JSON loaders so that every entry point accepts the same spellings
and units.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from bond_engine.api.routes.common import spec_to_bond
from bond_engine.api.schemas.bond import BondSpec
from bond_engine.data_loader.csv_loader import bond_from_mapping, load_bonds_csv
from bond_engine.domain.enums import DayCountConvention, parse_day_count
from bond_engine.domain.models import normalize_coupon_rate
from bond_engine.main import app
from bond_engine.services.pricing_service import price_single

client = TestClient(app)


# ---------------------------------------------------------------- day count

@pytest.mark.parametrize(
    "text,expected",
    [
        ("ACT/365F", DayCountConvention.ACT_365_FIXED),
        ("act/365f", DayCountConvention.ACT_365_FIXED),
        ("ACT/365", DayCountConvention.ACT_365_FIXED),
        ("ACT/365 Fixed", DayCountConvention.ACT_365_FIXED),
        ("30/360", DayCountConvention.THIRTY_360_US),
        ("30/360 US", DayCountConvention.THIRTY_360_US),
        ("30/360 Bond Basis", DayCountConvention.THIRTY_360_US),
        ("30E/360", DayCountConvention.THIRTY_E_360_EUROPEAN),
        ("30E/360 Eurobond", DayCountConvention.THIRTY_E_360_EUROPEAN),
        ("ACT/ACT", DayCountConvention.ACT_ACT_ISDA),
        ("ACT/ACT-ICMA", DayCountConvention.ACT_ACT_ICMA),
        ("ICMA", DayCountConvention.ACT_ACT_ICMA),
        ("ISDA", DayCountConvention.ACT_ACT_ISDA),
    ],
)
def test_day_count_aliases(text, expected):
    assert parse_day_count(text) is expected


def test_day_count_alias_is_enum_member():
    # aliases resolve to real enum members, not strings
    assert isinstance(parse_day_count("ACT/365F"), DayCountConvention)


def test_day_count_invalid_rejected():
    with pytest.raises(ValueError):
        parse_day_count("ACT/ACT AFBC")


# ---------------------------------------------------------- coupon units

@pytest.mark.parametrize(
    "value,expected",
    [
        (0.05, 0.05),      # decimal stays decimal
        (5.0, 0.05),       # percent -> decimal
        (6.25, 0.0625),
        (1.0, 1.0),        # boundary: |x| <= 1 is decimal (100%)
        (0.0, 0.0),        # zero coupon
        ("5%", 0.05),
        ("6.25%", 0.0625),
        ("0.05", 0.05),
        ("5", 0.05),
        (" 7.5 ", 0.075),
    ],
)
def test_normalize_coupon_rate(value, expected):
    assert normalize_coupon_rate(value) == pytest.approx(expected)


def test_normalize_coupon_rate_no_double_conversion():
    once = normalize_coupon_rate(5.0)
    assert normalize_coupon_rate(once) == pytest.approx(once)  # 0.05 stays 0.05


def test_normalize_coupon_rate_invalid():
    with pytest.raises(ValueError):
        normalize_coupon_rate("abc")


# ------------------------------------------------- spec / loader equivalence

def _spec(**over):
    base = dict(
        bond_id="X",
        face_value=100.0,
        coupon_rate=0.05,
        issue_date="2020-01-15",
        settlement_date="2024-07-15",
        maturity_date="2030-01-15",
        coupon_frequency=2,
        day_count="ACT/ACT ISDA",
        business_day_convention="Modified Following",
        calendar="WeekendsOnly",
        currency="USD",
        bond_type="FixedRate",
    )
    base.update(over)
    return BondSpec(**base)


def test_spec_to_bond_accepts_percent_and_alias():
    b = spec_to_bond(_spec(coupon_rate=5.0, day_count="ACT/365F"))
    assert b.coupon_rate == pytest.approx(0.05)
    assert b.day_count is DayCountConvention.ACT_365_FIXED


def test_spec_percent_alias_equivalent_to_decimal_canonical():
    a = spec_to_bond(_spec(coupon_rate=5.0, day_count="ACT/365F"))
    b = spec_to_bond(_spec(coupon_rate=0.05, day_count="ACT/365 Fixed"))
    assert a == b


def test_bond_from_mapping_percent_and_alias():
    bond = bond_from_mapping({
        "bond_id": "M1",
        "coupon_rate": "5%",
        "issue_date": "2020-01-15",
        "maturity_date": "2030-01-15",
        "day_count": "ACT/365F",
    })
    assert bond.coupon_rate == pytest.approx(0.05)
    assert bond.day_count is DayCountConvention.ACT_365_FIXED


def test_bond_from_mapping_decimal_not_double_converted():
    bond = bond_from_mapping({
        "bond_id": "M2",
        "coupon_rate": 0.05,
        "issue_date": "2020-01-15",
        "maturity_date": "2030-01-15",
    })
    assert bond.coupon_rate == pytest.approx(0.05)


def test_bond_from_mapping_bad_day_count_raises():
    with pytest.raises(Exception):
        bond_from_mapping({
            "bond_id": "M3",
            "issue_date": "2020-01-15",
            "maturity_date": "2030-01-15",
            "day_count": "NOT/A CONVENTION",
        })


# ------------------------------------------------------------------ pricing

def _price_via_api(bond_dict, y=0.05):
    r = client.post("/api/v1/bonds/price", json={"bond": bond_dict, "yield": y})
    assert r.status_code == 200, r.text
    return r.json()


def test_api_percent_coupon_and_alias_matches_decimal():
    canonical = _price_via_api(_spec(coupon_rate=0.05, day_count="ACT/365 Fixed").model_dump(mode="json"))
    alias = _price_via_api(_spec(coupon_rate=5.0, day_count="ACT/365F").model_dump(mode="json"))
    for k in ("clean_price", "dirty_price", "accrued_interest", "num_cashflows"):
        assert alias[k] == pytest.approx(canonical[k], abs=1e-9)


def test_api_rejects_bad_day_count():
    r = client.post(
        "/api/v1/bonds/price",
        json={"bond": _spec(day_count="BOGUS").model_dump(mode="json"), "yield": 0.05},
    )
    # invalid enum value is caught inside spec_to_bond -> 400/422
    assert r.status_code in (400, 422)


@pytest.mark.parametrize(
    "coupon,expected",
    [(5.0, 0.05), (6.0, 0.06), (0.05, 0.05)],
)
def test_batch_percent_coupons(coupon, expected):
    bonds = [
        _spec(bond_id=f"P{coupon}-{i}", coupon_rate=coupon).model_dump(mode="json")
        for i in range(2)
    ]
    r = client.post("/api/v1/bonds/batch-price", json={"bonds": bonds, "yield": 0.05})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["succeeded"] == 2 and body["failed"] == 0
    # all rows used identical input -> identical prices
    assert body["results"][0]["clean_price"] == pytest.approx(body["results"][1]["clean_price"])


def test_sample_bonds_csv_loads_and_prices():
    """Every bond in data/sample_bonds.csv (incl. zero coupon) loads and prices."""
    from pathlib import Path

    bonds = load_bonds_csv(Path(__file__).resolve().parents[2] / "data" / "sample_bonds.csv")
    assert len(bonds) >= 3
    zero = [b for b in bonds if b.is_zero_coupon()]
    assert zero, "expected at least one zero-coupon bond in the sample data"
    # some synthetic sample bonds have already matured by their settlement
    # date; only live bonds are priceable
    live = [b for b in bonds if b.effective_settlement() <= b.effective_maturity()]
    assert len(live) >= 3
    assert any(b.is_zero_coupon() for b in live)
    for b in live:
        res = price_single(b, annual_yield=0.05).price
        assert res.clean_price == pytest.approx(res.dirty_price - res.accrued_interest, abs=1e-8)
        assert res.dirty_price > 0
    for z in [b for b in zero if b.effective_settlement() <= b.effective_maturity()]:
        res = price_single(z, annual_yield=0.05).price
        assert res.accrued_interest == pytest.approx(0.0, abs=1e-10)
        # zero coupon: dirty == clean
        assert res.clean_price == pytest.approx(res.dirty_price, abs=1e-8)


def test_zero_coupon_via_api_percent_alias():
    """Zero-coupon bond submitted with percent-style fields prices correctly."""
    spec = _spec(
        bond_id="ZERO-API",
        coupon_rate=0.0,
        bond_type="ZeroCoupon",
        day_count="ACT/365F",
        maturity_date="2030-01-15",
    ).model_dump(mode="json")
    body = _price_via_api(spec, y=0.05)
    assert body["accrued_interest"] == pytest.approx(0.0, abs=1e-10)
    assert body["clean_price"] == pytest.approx(body["dirty_price"], abs=1e-8)
    assert body["clean_price"] < 100.0  # discount bond at positive yield
