"""Unit tests for schedule generation."""

from __future__ import annotations

from datetime import date

import pytest

from bond_engine.domain.enums import BondType, CouponFrequency
from bond_engine.domain.exceptions import ScheduleError, ValidationError
from bond_engine.schedules.cashflows import build_cashflows
from bond_engine.schedules.generator import generate_schedule
from tests.conftest import make_bond


def test_annual_schedule_count():
    b = make_bond(issue_date=date(2020, 1, 1), maturity_date=date(2025, 1, 1),
                  coupon_frequency=CouponFrequency.ANNUAL)
    s = generate_schedule(b)
    assert len(s.periods) == 5
    assert s.periods[-1].end == date(2025, 1, 1)


def test_semiannual_schedule_count():
    b = make_bond(issue_date=date(2020, 1, 15), maturity_date=date(2025, 1, 15),
                  coupon_frequency=CouponFrequency.SEMIANNUAL)
    s = generate_schedule(b)
    assert len(s.periods) == 10


def test_monthly_schedule():
    b = make_bond(issue_date=date(2024, 1, 31), maturity_date=date(2024, 12, 31),
                  coupon_frequency=CouponFrequency.MONTHLY)
    s = generate_schedule(b)
    ends = [p.end for p in s.periods]
    assert ends == sorted(ends)
    assert len(set(ends)) == len(ends)


def test_schedule_dates_strictly_increasing():
    b = make_bond()
    s = generate_schedule(b)
    ends = [p.end for p in s.periods]
    assert ends == sorted(ends)
    assert len(set(ends)) == len(ends)


def test_first_coupon_short_period():
    # issue 2020-03-01, maturity 2025-01-15 semiannual -> first coupon ~2020-07-15
    b = make_bond(issue_date=date(2020, 3, 1), maturity_date=date(2025, 1, 15),
                  coupon_frequency=CouponFrequency.SEMIANNUAL)
    s = generate_schedule(b)
    first = s.periods[0]
    assert first.start == date(2020, 3, 1)
    assert first.end < date(2020, 8, 1)  # short first period
    assert first.end > date(2020, 3, 1)


def test_explicit_first_coupon_long_first_period():
    # first_coupon 2020-09-15 with semiannual -> long first coupon
    b = make_bond(issue_date=date(2020, 1, 15), maturity_date=date(2025, 1, 15),
                  coupon_frequency=CouponFrequency.SEMIANNUAL,
                  first_coupon_date=date(2020, 9, 15))
    s = generate_schedule(b)
    assert s.periods[0].end == date(2020, 9, 15)
    assert s.periods[0].end - s.periods[0].start > __import__('datetime').timedelta(days=180)


def test_zero_coupon_single_payment():
    b = make_bond(coupon_rate=0.0, bond_type=BondType.ZERO_COUPON)
    s = generate_schedule(b)
    flows = build_cashflows(b, s)
    assert len(flows) == 1
    assert flows[0].coupon_amount == 0.0
    assert flows[0].principal_amount == 100.0
    assert flows[0].total_amount == 100.0


def test_principal_repaid_once():
    b = make_bond()
    flows = build_cashflows(b, generate_schedule(b))
    principals = [f.principal_amount for f in flows]
    assert sum(1 for p in principals if p > 0) == 1
    assert principals[-1] == b.face_value


def test_unsupported_bond_type_rejected():
    b = make_bond(bond_type=BondType.FLOATING_RATE)
    with pytest.raises(ValidationError):
        generate_schedule(b)


def test_maturity_before_issue_rejected():
    b = make_bond(issue_date=date(2025, 1, 1), maturity_date=date(2024, 1, 1))
    with pytest.raises(ValidationError):
        generate_schedule(b)


def test_settlement_after_maturity_rejected():
    b = make_bond(settlement_date=date(2031, 1, 1))
    with pytest.raises(ValidationError):
        generate_schedule(b)
