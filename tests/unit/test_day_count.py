"""Unit tests for day-count conventions."""

from __future__ import annotations

from datetime import date

import pytest

from bond_engine.conventions.day_count import (
    act_360,
    act_365_fixed,
    act_act_icma,
    act_act_isda,
    thirty_360_us,
    thirty_e_360_european,
    year_fraction,
)
from bond_engine.domain.enums import DayCountConvention
from bond_engine.domain.exceptions import ValidationError


def test_act_360_simple():
    assert act_360(date(2024, 1, 1), date(2024, 7, 1)) == pytest.approx(182 / 360)


def test_act_365_leap_year_still_365():
    # ACT/365 Fixed always uses 365 even in leap years
    assert act_365_fixed(date(2024, 1, 1), date(2024, 12, 31)) == pytest.approx(365 / 365)
    assert act_365_fixed(date(2023, 1, 1), date(2023, 12, 31)) == pytest.approx(364 / 365)


def test_act_act_isda_full_year_nonleap():
    assert act_act_isda(date(2023, 1, 1), date(2024, 1, 1)) == pytest.approx(1.0)


def test_act_act_isda_leap_year():
    assert act_act_isda(date(2024, 1, 1), date(2025, 1, 1)) == pytest.approx(1.0)


def test_act_act_isda_crosses_year_boundary():
    # 2023-07-01 -> 2024-07-01: half of 2023 (184/365) + half of 2024 (182/366)
    f = act_act_isda(date(2023, 7, 1), date(2024, 7, 1))
    expected = (184 / 365) + (182 / 366)
    assert f == pytest.approx(expected)


def test_act_act_icma_full_period():
    f = act_act_icma(
        date(2024, 1, 15), date(2024, 7, 15),
        date(2024, 1, 15), date(2024, 7, 15), frequency=2,
    )
    assert f == pytest.approx(0.5)


def test_act_act_icma_half_period():
    f = act_act_icma(
        date(2024, 1, 15), date(2024, 4, 15),
        date(2024, 1, 15), date(2024, 7, 15), frequency=2,
    )
    days = (date(2024, 4, 15) - date(2024, 1, 15)).days
    period_days = (date(2024, 7, 15) - date(2024, 1, 15)).days
    assert f == pytest.approx((days / period_days) / 2)


def test_30_360_us_month_end():
    # Jan 31 -> Feb 28 (non-leap): US 30/360 -> dd1=30, dd2=30 (Feb EOM) => 30 days
    f = thirty_360_us(date(2023, 1, 31), date(2023, 2, 28))
    assert f == pytest.approx(30 / 360)
    # Jan 30 -> Feb 28: dd1=30, d2 Feb EOM -> dd2=30 => 30 days
    assert thirty_360_us(date(2023, 1, 30), date(2023, 2, 28)) == pytest.approx(30 / 360)
    # Jan 15 -> Feb 28: dd1=15, d2 stays 28 => 43 days
    assert thirty_360_us(date(2023, 1, 15), date(2023, 2, 28)) == pytest.approx(43 / 360)


def test_30_360_us_basic():
    f = thirty_360_us(date(2023, 1, 15), date(2023, 7, 15))
    assert f == pytest.approx(0.5)


def test_30e_360_european():
    f = thirty_e_360_european(date(2023, 1, 31), date(2023, 7, 31))
    assert f == pytest.approx(0.5)


def test_day_count_dispatch():
    f = year_fraction(DayCountConvention.ACT_360, date(2024, 1, 1), date(2024, 2, 1))
    assert f == pytest.approx(31 / 360)


def test_day_count_rejects_inverted_dates():
    with pytest.raises(ValidationError):
        act_360(date(2024, 2, 1), date(2024, 1, 1))


def test_icma_requires_period():
    with pytest.raises(ValidationError):
        year_fraction(DayCountConvention.ACT_ACT_ICMA, date(2024, 1, 1), date(2024, 2, 1))
