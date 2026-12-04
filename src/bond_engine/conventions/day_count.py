"""Day-count fraction implementations.

Supported conventions:
  ACT/ACT ISDA      - actual days split at calendar year boundaries, each
                      portion divided by the number of days in that year.
  ACT/ACT ICMA      - actual days in accrual period divided by the actual
                      days in the reference coupon period, scaled by the
                      coupon frequency (requires schedule reference dates).
  ACT/360           - actual days / 360.
  ACT/365 Fixed     - actual days / 365.
  30/360 US         - 30/360 Bond Basis (NASD) with February end-of-month rules.
  30E/360 European  - 30E/360 (Eurobond basis), simple day capping at 30.

All functions return a year fraction as a float and accept date objects where
d1 <= d2. Negative periods are rejected by the validators.
"""

from __future__ import annotations

import calendar
from datetime import date

from bond_engine.domain.enums import DayCountConvention
from bond_engine.domain.exceptions import ValidationError


def _check_order(d1: date, d2: date) -> None:
    if d2 < d1:
        raise ValidationError(f"day-count end date {d2} precedes start date {d1}")


def _is_feb_end(d: date) -> bool:
    return d.month == 2 and d.day == calendar.monthrange(d.year, 2)[1]


def _is_month_end(d: date) -> bool:
    return d.day == calendar.monthrange(d.year, d.month)[1]


def act_act_isda(d1: date, d2: date) -> float:
    """ACT/ACT ISDA (also called ACT/ACT, ICMA Rule 251 equivalent split)."""
    _check_order(d1, d2)
    if d1 == d2:
        return 0.0
    total = 0.0
    seg_start = d1
    while seg_start < d2:
        # end of current calendar year
        dec31 = date(seg_start.year, 12, 31)
        if d2 <= dec31:
            seg_end = d2
            total += (seg_end - seg_start).days / (366 if calendar.isleap(seg_start.year) else 365)
            break
        # segment covers seg_start .. Dec 31 inclusive of Dec 31? Use half-open [seg_start, Jan1)
        jan1_next = date(seg_start.year + 1, 1, 1)
        total += (jan1_next - seg_start).days / (366 if calendar.isleap(seg_start.year) else 365)
        seg_start = jan1_next
    return total


def act_act_icma(d1: date, d2: date, period_start: date, period_end: date, frequency: int) -> float:
    """ACT/ACT ICMA year fraction.

    fraction = (actual days in [d1,d2) / actual days in coupon period) / frequency.
    d1 and d2 must lie within [period_start, period_end].
    """
    _check_order(d1, d2)
    _check_order(period_start, period_end)
    if period_end <= period_start:
        raise ValidationError("ICMA reference coupon period is invalid")
    if d1 < period_start or d2 > period_end:
        raise ValidationError("accrual dates must lie inside the reference coupon period")
    period_days = (period_end - period_start).days
    if period_days <= 0:
        raise ValidationError("reference coupon period has non-positive length")
    if frequency <= 0:
        raise ValidationError("frequency must be positive")
    return ((d2 - d1).days / period_days) / frequency


def act_360(d1: date, d2: date) -> float:
    _check_order(d1, d2)
    return (d2 - d1).days / 360.0


def act_365_fixed(d1: date, d2: date) -> float:
    _check_order(d1, d2)
    return (d2 - d1).days / 365.0


def thirty_360_us(d1: date, d2: date) -> float:
    """30/360 US (Bond basis / NASD)."""
    _check_order(d1, d2)
    # 30/360 US (Bond basis / NASD):
    #  - if d1 is the last day of February, treat day1 as 30.
    #  - if d1.day == 31, treat day1 as 30.
    #  - if day1 == 30 (after adjustment) and d2.day == 31 or d2 is last
    #    day of February, treat day2 as 30.
    dd1 = 30 if (_is_feb_end(d1) or d1.day == 31) else d1.day
    if dd1 == 30 and (d2.day == 31 or _is_feb_end(d2)):
        dd2 = 30
    else:
        dd2 = d2.day
    days = 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)
    return days / 360.0


def thirty_e_360_european(d1: date, d2: date) -> float:
    """30E/360 European (Eurobond basis)."""
    _check_order(d1, d2)
    dd1 = min(d1.day, 30)
    dd2 = min(d2.day, 30)
    days = 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)
    return days / 360.0


def year_fraction(
    convention: DayCountConvention,
    d1: date,
    d2: date,
    frequency: int = 1,
    period_start: date | None = None,
    period_end: date | None = None,
) -> float:
    """Dispatch to the requested day-count convention."""
    if convention == DayCountConvention.ACT_ACT_ISDA:
        return act_act_isda(d1, d2)
    if convention == DayCountConvention.ACT_ACT_ICMA:
        if period_start is None or period_end is None:
            raise ValidationError("ACT/ACT ICMA requires period_start and period_end")
        return act_act_icma(d1, d2, period_start, period_end, frequency)
    if convention == DayCountConvention.ACT_360:
        return act_360(d1, d2)
    if convention == DayCountConvention.ACT_365_FIXED:
        return act_365_fixed(d1, d2)
    if convention == DayCountConvention.THIRTY_360_US:
        return thirty_360_us(d1, d2)
    if convention == DayCountConvention.THIRTY_E_360_EUROPEAN:
        return thirty_e_360_european(d1, d2)
    raise ValidationError(f"unsupported day-count convention: {convention}")


def days_between(d1: date, d2: date) -> int:
    """Actual days between two dates (d2 - d1)."""
    return (d2 - d1).days
