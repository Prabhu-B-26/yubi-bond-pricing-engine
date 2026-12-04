"""Coupon schedule generation.

Schedules are generated backward from the maturity date (standard street
convention), with an optional explicit first coupon date to support short or
long first coupon periods. End-of-month consistency is preserved: if the
maturity date is the last day of its month, all generated dates are month-end.

Business-day adjustment is applied to payment dates only; accrual fractions
always use the unadjusted period boundaries.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from bond_engine.conventions.calendars import Calendar
from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
)
from bond_engine.domain.exceptions import ScheduleError, ValidationError
from bond_engine.domain.models import Bond


def _days_in_month(y: int, m: int) -> int:
    return calendar.monthrange(y, m)[1]


def add_months(d: date, months: int, eom: bool) -> date:
    """Add `months` (may be negative) preserving end-of-month when eom=True."""
    total = d.year * 12 + (d.month - 1) + months
    y, m = divmod(total, 12)
    m += 1
    if eom:
        day = _days_in_month(y, m)
    else:
        day = min(d.day, _days_in_month(y, m))
    return date(y, m, day)


@dataclass(frozen=True)
class SchedulePeriod:
    """One coupon accrual period (unadjusted boundaries)."""

    start: date  # accrual start (previous coupon date or issue date)
    end: date    # accrual end / nominal coupon date (unadjusted)
    payment_date: date  # business-day adjusted payment date
    is_first: bool
    is_last: bool


@dataclass(frozen=True)
class CouponSchedule:
    bond_id: str
    periods: tuple[SchedulePeriod, ...]
    coupon_dates_unadjusted: tuple[date, ...]

    @property
    def first_date(self) -> date:
        return self.periods[0].start

    @property
    def maturity(self) -> date:
        return self.periods[-1].end


def _regular_coupon_dates(
    start_anchor: date,
    end_anchor: date,
    months_per_period: int,
    eom: bool,
) -> list[date]:
    """Generate coupon dates strictly between start_anchor and end_anchor,
    stepping backward from end_anchor."""
    dates: list[date] = [end_anchor]
    cur = end_anchor
    while True:
        prev = add_months(cur, -months_per_period, eom=eom)
        if prev <= start_anchor:
            break
        dates.append(prev)
        cur = prev
    dates.reverse()
    return dates


def generate_schedule(bond: Bond) -> CouponSchedule:
    """Generate the coupon schedule for a bond."""
    if bond.bond_type in (BondType.FLOATING_RATE, BondType.CALLABLE, BondType.PUTTABLE):
        raise ValidationError(
            f"bond type {bond.bond_type.value} is not supported; "
            "only FixedRate and ZeroCoupon bonds are implemented"
        )

    issue = bond.issue_date
    maturity = bond.effective_maturity()
    settlement = bond.effective_settlement()

    if maturity <= issue:
        raise ValidationError("maturity_date must be after issue_date")
    if settlement > maturity:
        raise ValidationError("settlement_date must not be after maturity_date")
    if bond.first_coupon_date is not None and bond.first_coupon_date <= issue:
        raise ValidationError("first_coupon_date must be after issue_date")
    if bond.last_coupon_date is not None and bond.last_coupon_date > maturity:
        raise ValidationError("last_coupon_date must not be after maturity_date")

    freq = bond.coupon_frequency
    months = freq.months_per_period
    cal = Calendar(bond.calendar)
    bdc = bond.business_day_convention
    eom = maturity.day == _days_in_month(maturity.year, maturity.month)

    if bond.is_zero_coupon() or freq.periods_per_year == 0:
        # single bullet payment at maturity
        pay = cal.adjust(maturity, bdc)
        period = SchedulePeriod(issue, maturity, pay, True, True)
        return CouponSchedule(bond.bond_id, (period,), (maturity,))

    # Determine the anchor for backward generation.
    # If first_coupon_date is provided, coupons run first_coupon -> ... -> maturity.
    # Otherwise coupons run on a regular grid anchored at maturity back to issue.
    if bond.first_coupon_date is not None:
        first_cpn = bond.first_coupon_date
        if first_cpn >= maturity:
            raise ValidationError("first_coupon_date must be before maturity_date")
        regular = _regular_coupon_dates(first_cpn, maturity, months, eom)
        coupon_dates = [first_cpn] + [d for d in regular if d > first_cpn]
        # ensure maturity included
        if coupon_dates[-1] != maturity:
            coupon_dates.append(maturity)
    else:
        # regular grid backward from maturity; first coupon is first date > issue
        all_dates = [maturity]
        cur = maturity
        while True:
            prev = add_months(cur, -months, eom=eom)
            if prev <= issue:
                break
            all_dates.append(prev)
            cur = prev
        all_dates.reverse()
        if not all_dates:
            raise ScheduleError("could not generate any coupon dates")
        coupon_dates = all_dates
        first_cpn = coupon_dates[0]

    # Optional last_coupon_date: restrict final period boundary.
    if bond.last_coupon_date is not None:
        # last coupon date acts as an additional explicit coupon boundary
        if bond.last_coupon_date not in coupon_dates:
            coupon_dates.append(bond.last_coupon_date)
            coupon_dates = sorted(set(coupon_dates))

    # Build periods: boundaries = [issue] + coupon_dates
    boundaries = [issue] + coupon_dates
    if boundaries[-1] != maturity:
        boundaries.append(maturity)
        coupon_dates = sorted(set(coupon_dates + [maturity]))

    if len(set(boundaries)) != len(boundaries):
        raise ScheduleError("duplicate schedule dates detected")
    if any(boundaries[i + 1] <= boundaries[i] for i in range(len(boundaries) - 1)):
        raise ScheduleError("schedule dates are not strictly increasing")

    periods: list[SchedulePeriod] = []
    for i in range(len(boundaries) - 1):
        start, end = boundaries[i], boundaries[i + 1]
        pay = cal.adjust(end, bdc)
        periods.append(SchedulePeriod(start, end, pay, i == 0, i == len(boundaries) - 2))

    # Guard against payment-date collisions after adjustment.
    pays = [p.payment_date for p in periods]
    if len(set(pays)) != len(pays):
        raise ScheduleError(
            "business-day adjustment produced duplicate payment dates; "
            "choose a different calendar or convention"
        )

    return CouponSchedule(
        bond_id=bond.bond_id,
        periods=tuple(periods),
        coupon_dates_unadjusted=tuple(boundaries[1:]),
    )


def coupon_dates_between(schedule: CouponSchedule, d1: date, d2: date) -> list[date]:
    """Return unadjusted coupon dates in (d1, d2]."""
    return [d for d in schedule.coupon_dates_unadjusted if d1 < d <= d2]
