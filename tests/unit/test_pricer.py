"""Unit tests for pricing: clean/dirty/accrued, par/premium/discount."""

from __future__ import annotations

import math
from datetime import date

import pytest

from bond_engine.domain.enums import CouponFrequency, DayCountConvention
from bond_engine.pricing.bond_pricer import price_bond
from bond_engine.services.pricing_service import price_single
from tests.conftest import make_bond


def test_price_finite(par_bond):
    r = price_single(par_bond, annual_yield=0.05)
    for v in (r.price.dirty_price, r.price.clean_price, r.price.accrued_interest):
        assert math.isfinite(v)


def test_clean_plus_accrued_equals_dirty(par_bond):
    r = price_single(par_bond, annual_yield=0.05)
    assert r.price.clean_price + r.price.accrued_interest == pytest.approx(r.price.dirty_price)


def test_par_bond_at_par_yield():
    # settlement on a coupon date, coupon == yield => clean price ~ 100
    b = make_bond(
        issue_date=date(2020, 1, 1), settlement_date=date(2024, 1, 1),
        maturity_date=date(2029, 1, 1), coupon_rate=0.05,
        coupon_frequency=CouponFrequency.ANNUAL,
        day_count=DayCountConvention.THIRTY_360_US,
    )
    r = price_single(b, annual_yield=0.05)
    assert r.price.clean_price == pytest.approx(100.0, abs=0.01)
    assert r.price.accrued_interest == pytest.approx(0.0, abs=1e-9)


def test_premium_bond_prices_above_par(premium_bond):
    r = price_single(premium_bond, annual_yield=0.04)
    assert r.price.clean_price > 100.0


def test_discount_bond_prices_below_par(discount_bond):
    r = price_single(discount_bond, annual_yield=0.06)
    assert r.price.clean_price < 100.0


def test_price_decreases_with_yield(discount_bond):
    p1 = price_single(discount_bond, annual_yield=0.03).price.dirty_price
    p2 = price_single(discount_bond, annual_yield=0.05).price.dirty_price
    p3 = price_single(discount_bond, annual_yield=0.07).price.dirty_price
    assert p1 > p2 > p3


def test_zero_coupon_no_coupons(zero_bond):
    r = price_single(zero_bond, annual_yield=0.05)
    assert r.price.num_cashflows == 1
    assert all(abs(cf.amount - 100.0) < 1e-9 or cf.amount != 0 for cf in r.price.cashflows)
    # zero coupon: price = face / (1+y)^T approx
    assert 0 < r.price.clean_price < 100.0


def test_settlement_on_coupon_date_zero_accrued():
    b = make_bond(
        issue_date=date(2020, 1, 15), settlement_date=date(2024, 1, 15),
        maturity_date=date(2030, 1, 15), coupon_rate=0.05,
        coupon_frequency=CouponFrequency.SEMIANNUAL,
    )
    r = price_single(b, annual_yield=0.05)
    assert r.price.accrued_interest == pytest.approx(0.0, abs=1e-8)


def test_accrued_between_coupon_dates(par_bond):
    r = price_single(par_bond, annual_yield=0.05)
    assert r.price.accrued_interest > 0


def test_near_maturity_single_cashflow():
    b = make_bond(
        issue_date=date(2020, 1, 15), settlement_date=date(2029, 12, 1),
        maturity_date=date(2030, 1, 15), coupon_rate=0.05,
        coupon_frequency=CouponFrequency.SEMIANNUAL,
    )
    r = price_single(b, annual_yield=0.05)
    assert r.price.num_cashflows == 1


def test_irregular_first_coupon_priced():
    b = make_bond(
        issue_date=date(2020, 3, 1), settlement_date=date(2024, 7, 15),
        maturity_date=date(2030, 1, 15), coupon_rate=0.05,
        coupon_frequency=CouponFrequency.SEMIANNUAL,
        first_coupon_date=date(2020, 9, 15),
    )
    r = price_single(b, annual_yield=0.05)
    assert math.isfinite(r.price.clean_price)


def test_batch_agrees_with_single(par_bond):
    from bond_engine.services.pricing_service import price_batch
    single = price_single(par_bond, annual_yield=0.05)
    batch = price_batch([par_bond, par_bond], annual_yield=0.05)
    assert batch[0].price.clean_price == single.price.clean_price
    assert batch[1].price.clean_price == single.price.clean_price


def test_curve_pricing_smoke(par_bond):
    from bond_engine.market_data.yield_curves import CurvePoint
    pts = [CurvePoint(0.5, 0.04), CurvePoint(1, 0.042), CurvePoint(5, 0.045), CurvePoint(10, 0.047)]
    r = price_single(par_bond, curve_points=pts)
    assert math.isfinite(r.price.clean_price)
    assert r.price.clean_price > 0
