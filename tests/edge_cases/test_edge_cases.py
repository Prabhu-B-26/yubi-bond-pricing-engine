"""Edge-case and invalid-input tests."""

from __future__ import annotations

from datetime import date

import math

import pytest

from bond_engine.domain.enums import BondType, CouponFrequency
from bond_engine.domain.exceptions import (
    ConvergenceError,
    MarketDataError,
    ScheduleError,
    UnsupportedFeatureError,
    ValidationError,
)
from bond_engine.market_data.yield_curves import ZeroCurve
from bond_engine.services.pricing_service import price_single, yield_to_maturity
from tests.conftest import make_bond


def test_negative_face_value_rejected():
    b = make_bond(face_value=-100)
    with pytest.raises(ValidationError):
        price_single(b, annual_yield=0.05)


def test_zero_face_value_rejected():
    b = make_bond(face_value=0)
    with pytest.raises(ValidationError):
        price_single(b, annual_yield=0.05)


def test_negative_coupon_rejected():
    b = make_bond(coupon_rate=-0.01)
    with pytest.raises(ValidationError):
        price_single(b, annual_yield=0.05)


def test_coupon_above_100pct_rejected():
    b = make_bond(coupon_rate=1.5)
    with pytest.raises(ValidationError):
        price_single(b, annual_yield=0.05)


def test_invalid_frequency_rejected():
    b = make_bond(coupon_frequency=3)  # not a valid CouponFrequency
    with pytest.raises(Exception):
        price_single(b, annual_yield=0.05)


def test_callable_rejected():
    b = make_bond(bond_type=BondType.CALLABLE)
    with pytest.raises((ValidationError, UnsupportedFeatureError)):
        price_single(b, annual_yield=0.05)


def test_puttable_rejected():
    b = make_bond(bond_type=BondType.PUTTABLE)
    with pytest.raises((ValidationError, UnsupportedFeatureError)):
        price_single(b, annual_yield=0.05)


def test_nan_yield_rejected():
    b = make_bond()
    with pytest.raises(ValidationError):
        price_single(b, annual_yield=float("nan"))


def test_infinite_yield_rejected():
    b = make_bond()
    with pytest.raises(ValidationError):
        price_single(b, annual_yield=float("inf"))


def test_missing_maturity_rejected():
    b = make_bond(maturity_date=None)
    with pytest.raises(Exception):
        price_single(b, annual_yield=0.05)


def test_settlement_equal_maturity_no_future_flows():
    b = make_bond(settlement_date=date(2030, 1, 15))
    with pytest.raises(Exception):
        price_single(b, annual_yield=0.05)


def test_invalid_curve_duplicate_tenors():
    with pytest.raises(MarketDataError):
        ZeroCurve.from_pairs([(1.0, 0.04), (1.0, 0.05)])


def test_invalid_curve_unsorted_rejected():
    # unsorted tenors are rejected by validation
    with pytest.raises(MarketDataError):
        ZeroCurve.from_pairs([(5.0, 0.05), (1.0, 0.04)])


def test_invalid_curve_nan_rate():
    with pytest.raises(MarketDataError):
        ZeroCurve.from_pairs([(1.0, float("nan"))])


def test_invalid_curve_negative_tenor():
    with pytest.raises(MarketDataError):
        ZeroCurve.from_pairs([(-1.0, 0.04)])


def test_extreme_valid_inputs():
    # very short bond, high coupon, settlement between dates
    b = make_bond(
        issue_date=date(2024, 1, 1), settlement_date=date(2024, 6, 15),
        maturity_date=date(2024, 12, 31), coupon_rate=0.20,
        coupon_frequency=CouponFrequency.QUARTERLY,
    )
    r = price_single(b, annual_yield=0.15)
    assert math.isfinite(r.price.clean_price)


def test_ytm_impossible_target():
    b = make_bond()
    # absurdly high price -> yield below -100% region may fail to bracket
    with pytest.raises((ConvergenceError, ValidationError)):
        yield_to_maturity(b, clean_price=100000.0)


def test_determinism():
    b = make_bond()
    r1 = price_single(b, annual_yield=0.045).price
    r2 = price_single(b, annual_yield=0.045).price
    assert r1.dirty_price == r2.dirty_price
    assert r1.clean_price == r2.clean_price
