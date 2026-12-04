"""Shared test fixtures."""

from __future__ import annotations

from datetime import date

import pytest

from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
    DayCountConvention,
)
from bond_engine.domain.models import Bond


def make_bond(**overrides) -> Bond:
    defaults = dict(
        bond_id="TEST",
        face_value=100.0,
        coupon_rate=0.05,
        issue_date=date(2020, 1, 15),
        settlement_date=date(2024, 7, 15),
        maturity_date=date(2030, 1, 15),
        coupon_frequency=CouponFrequency.SEMIANNUAL,
        day_count=DayCountConvention.ACT_ACT_ISDA,
        business_day_convention=BusinessDayConvention.MODIFIED_FOLLOWING,
        calendar=CalendarName.WEEKENDS_ONLY,
        bond_type=BondType.FIXED_RATE,
    )
    defaults.update(overrides)
    return Bond(**defaults)


@pytest.fixture
def par_bond() -> Bond:
    """Bond priced near par: coupon == yield, annual, ACT/365."""
    return make_bond(
        bond_id="PAR",
        coupon_rate=0.05,
        issue_date=date(2020, 1, 1),
        settlement_date=date(2024, 7, 1),
        maturity_date=date(2029, 1, 1),
        coupon_frequency=CouponFrequency.ANNUAL,
        day_count=DayCountConvention.ACT_365_FIXED,
    )


@pytest.fixture
def discount_bond() -> Bond:
    return make_bond(bond_id="DISC", coupon_rate=0.03)


@pytest.fixture
def premium_bond() -> Bond:
    return make_bond(bond_id="PREM", coupon_rate=0.08)


@pytest.fixture
def zero_bond() -> Bond:
    return make_bond(
        bond_id="ZERO",
        coupon_rate=0.0,
        bond_type=BondType.ZERO_COUPON,
        maturity_date=date(2030, 1, 15),
    )
