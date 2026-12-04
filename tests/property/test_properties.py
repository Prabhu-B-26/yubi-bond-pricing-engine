"""Property-based tests using Hypothesis."""

from __future__ import annotations

import math
from datetime import date, timedelta

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
    DayCountConvention,
)
from bond_engine.domain.models import Bond
from bond_engine.domain.exceptions import BondEngineError
from bond_engine.services.pricing_service import price_single


@given(
    coupon=st.floats(min_value=0.0, max_value=0.15),
    ytm=st.floats(min_value=-0.02, max_value=0.15),
    years=st.integers(min_value=1, max_value=15),
)
@settings(max_examples=30, deadline=None)
def test_property_price_finite_and_positive(coupon, ytm, years):
    issue = date(2020, 1, 15)
    settle = date(2024, 6, 15)
    maturity = date(settle.year + years, 1, 15)
    b = Bond(
        bond_id="PROP",
        face_value=100.0,
        coupon_rate=coupon,
        issue_date=issue,
        settlement_date=settle,
        maturity_date=maturity,
        coupon_frequency=CouponFrequency.SEMIANNUAL,
        day_count=DayCountConvention.ACT_ACT_ISDA,
    )
    r = price_single(b, annual_yield=ytm)
    assert math.isfinite(r.price.clean_price)
    assert math.isfinite(r.price.dirty_price)
    assert r.price.dirty_price > 0
    assert r.price.clean_price + r.price.accrued_interest == pytest.approx(
        r.price.dirty_price, abs=1e-8
    )


@given(
    coupon=st.floats(min_value=0.01, max_value=0.12),
)
@settings(max_examples=15, deadline=None)
def test_property_price_monotone_in_yield(coupon):
    issue = date(2020, 1, 15)
    b = Bond(
        bond_id="PROP2",
        face_value=100.0,
        coupon_rate=coupon,
        issue_date=issue,
        settlement_date=date(2024, 6, 15),
        maturity_date=date(2030, 1, 15),
        coupon_frequency=CouponFrequency.SEMIANNUAL,
    )
    p1 = price_single(b, annual_yield=0.03).price.dirty_price
    p2 = price_single(b, annual_yield=0.06).price.dirty_price
    assert p1 > p2
