"""Financial invariant tests (the 13 required invariants)."""

from __future__ import annotations

import math

import pytest

from bond_engine.domain.enums import BondType, CouponFrequency
from bond_engine.pricing.bond_pricer import price_bond
from bond_engine.schedules.cashflows import build_cashflows
from bond_engine.schedules.generator import generate_schedule
from bond_engine.services.pricing_service import price_single
from tests.conftest import make_bond

BONDS = [
    make_bond(),
    make_bond(coupon_rate=0.0, bond_type=BondType.ZERO_COUPON),
    make_bond(coupon_frequency=CouponFrequency.ANNUAL),
    make_bond(coupon_frequency=CouponFrequency.QUARTERLY),
    make_bond(coupon_frequency=CouponFrequency.MONTHLY),
    make_bond(coupon_rate=0.10, coupon_frequency=CouponFrequency.ANNUAL),
    make_bond(issue_date=__import__('datetime').date(2019, 2, 28),
              settlement_date=__import__('datetime').date(2024, 2, 29),
              maturity_date=__import__('datetime').date(2029, 2, 28)),
]


@pytest.mark.parametrize("bond", BONDS, ids=lambda b: b.bond_id)
def test_invariant_finite_prices(bond):
    r = price_single(bond, annual_yield=0.05)
    assert math.isfinite(r.price.dirty_price)
    assert math.isfinite(r.price.clean_price)
    assert math.isfinite(r.price.accrued_interest)


def test_invariant_zero_coupon_no_coupons():
    b = make_bond(coupon_rate=0.0, bond_type=BondType.ZERO_COUPON)
    flows = build_cashflows(b, generate_schedule(b))
    assert all(f.coupon_amount == 0.0 for f in flows)
    assert len(flows) == 1


def test_invariant_principal_once():
    for bond in BONDS:
        flows = build_cashflows(bond, generate_schedule(bond))
        n_principal = sum(1 for f in flows if f.principal_amount > 0)
        assert n_principal == 1
        assert flows[-1].principal_amount == bond.face_value


def test_invariant_price_decreases_with_yield():
    b = make_bond()
    p_low = price_single(b, annual_yield=0.02).price.dirty_price
    p_high = price_single(b, annual_yield=0.08).price.dirty_price
    assert p_low > p_high


def test_invariant_clean_plus_accrued():
    for bond in BONDS:
        r = price_single(bond, annual_yield=0.05).price
        assert r.clean_price + r.accrued_interest == pytest.approx(r.dirty_price, abs=1e-8)


def test_invariant_schedule_ordered():
    for bond in BONDS:
        s = generate_schedule(bond)
        ends = [p.end for p in s.periods]
        assert ends == sorted(ends)


def test_invariant_no_duplicate_dates():
    for bond in BONDS:
        s = generate_schedule(bond)
        ends = [p.end for p in s.periods]
        pays = [p.payment_date for p in s.periods]
        assert len(set(ends)) == len(ends)
        assert len(set(pays)) == len(pays)


def test_invariant_deterministic():
    b = make_bond()
    a = price_single(b, annual_yield=0.0375).price
    c = price_single(b, annual_yield=0.0375).price
    assert a == c


def test_invariant_ytm_roundtrip():
    from bond_engine.services.pricing_service import yield_to_maturity
    for bond in BONDS[:4]:
        target = price_single(bond, annual_yield=0.045).price.clean_price
        res = yield_to_maturity(bond, clean_price=target)
        assert res.price_error < 1e-5


def test_invariant_batch_equals_single():
    from bond_engine.services.pricing_service import price_batch
    bs = BONDS[:3]
    singles = [price_single(b, annual_yield=0.05).price.clean_price for b in bs]
    batch = price_batch(bs, annual_yield=0.05)
    for s, b in zip(singles, batch):
        assert s == pytest.approx(b.price.clean_price)


def test_invariant_no_nan_inf():
    for bond in BONDS:
        r = price_single(bond, annual_yield=0.05).price
        for cf in r.cashflows:
            assert math.isfinite(cf.discount_factor)
            assert math.isfinite(cf.present_value)


def test_invariant_duration_dv01_consistency():
    from bond_engine.services.pricing_service import risk_metrics
    b = make_bond()
    rep = risk_metrics(b, 0.05)
    approx_dv01 = rep.duration.modified_duration * rep.sensitivity.base_dirty_price * 1e-4
    assert rep.dv01.dv01 == pytest.approx(approx_dv01, rel=0.02)


def test_invariant_daycount_convention_respected():
    from bond_engine.conventions.day_count import year_fraction
    from bond_engine.domain.enums import DayCountConvention
    d1, d2 = __import__('datetime').date(2024, 1, 1), __import__('datetime').date(2024, 7, 1)
    assert year_fraction(DayCountConvention.ACT_360, d1, d2) == pytest.approx(182 / 360)
    assert year_fraction(DayCountConvention.ACT_365_FIXED, d1, d2) == pytest.approx(182 / 365)
    # 30/360 US: Jan1->Jul1 = exactly 0.5
    assert year_fraction(DayCountConvention.THIRTY_360_US, d1, d2) == pytest.approx(0.5)
