"""Cash-flow construction from a coupon schedule."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from bond_engine.conventions.day_count import year_fraction
from bond_engine.domain.enums import DayCountConvention
from bond_engine.domain.models import Bond
from bond_engine.schedules.generator import CouponSchedule


@dataclass(frozen=True)
class CashFlow:
    """A single projected cash flow."""

    payment_date: date          # business-day adjusted
    unadjusted_date: date       # nominal coupon/maturity date
    coupon_amount: float        # coupon portion (0 for zero-coupon principal-only)
    principal_amount: float     # principal repaid at this date (once, at maturity)
    total_amount: float
    period_start: date          # unadjusted accrual start
    period_end: date            # unadjusted accrual end
    accrual_fraction: float     # year fraction of the full period (for coupon sizing)
    period_fraction_elapsed: float  # fraction of period elapsed at settlement (filled later)


def _coupon_amount(
    bond: Bond,
    period_start: date,
    period_end: date,
) -> float:
    """Coupon paid at period_end for accrual over [period_start, period_end)."""
    if bond.is_zero_coupon():
        return 0.0
    freq = bond.coupon_frequency.periods_per_year
    yf = year_fraction(
        bond.day_count,
        period_start,
        period_end,
        frequency=freq,
        period_start=period_start,
        period_end=period_end,
    )
    return bond.face_value * bond.coupon_rate * yf


def build_cashflows(bond: Bond, schedule: CouponSchedule) -> list[CashFlow]:
    """Build the list of future cash flows for pricing.

    Only cash flows with payment_date > settlement are returned for pricing,
    but `build_all_cashflows` exposes the full schedule.
    """
    freq = bond.coupon_frequency.periods_per_year
    flows: list[CashFlow] = []
    n = len(schedule.periods)
    for i, p in enumerate(schedule.periods):
        coupon = _coupon_amount(bond, p.start, p.end)
        principal = bond.face_value if i == n - 1 else 0.0
        # guard: principal repaid exactly once
        flows.append(
            CashFlow(
                payment_date=p.payment_date,
                unadjusted_date=p.end,
                coupon_amount=coupon,
                principal_amount=principal,
                total_amount=coupon + principal,
                period_start=p.start,
                period_end=p.end,
                accrual_fraction=year_fraction(
                    bond.day_count,
                    p.start,
                    p.end,
                    frequency=freq,
                    period_start=p.start,
                    period_end=p.end,
                ),
                period_fraction_elapsed=0.0,
            )
        )
    return flows


def accrued_interest(
    bond: Bond,
    schedule: CouponSchedule,
    settlement: date,
) -> float:
    """Accrued interest at settlement, in currency units of face_value.

    accrued = face * coupon_rate * yf(prev_boundary, settlement)
    where prev_boundary is the latest schedule boundary <= settlement
    (issue date or previous coupon date). For zero-coupon bonds accrued is 0.
    """
    if bond.is_zero_coupon():
        return 0.0
    boundaries = [bond.issue_date] + list(schedule.coupon_dates_unadjusted)
    # find enclosing period; settlement on a boundary belongs to next period
    prev = boundaries[0]
    nxt = boundaries[-1]
    for i in range(len(boundaries) - 1):
        if boundaries[i] <= settlement < boundaries[i + 1]:
            prev, nxt = boundaries[i], boundaries[i + 1]
            break
    if settlement <= bond.issue_date:
        return 0.0
    if settlement >= boundaries[-1]:
        return 0.0
    freq = bond.coupon_frequency.periods_per_year
    yf_elapsed = year_fraction(
        bond.day_count,
        prev,
        settlement,
        frequency=freq,
        period_start=prev,
        period_end=nxt,
    )
    return bond.face_value * bond.coupon_rate * yf_elapsed


def current_period(schedule: CouponSchedule, bond: Bond, settlement: date):
    """Return (prev_boundary, next_boundary) enclosing settlement."""
    boundaries = [bond.issue_date] + list(schedule.coupon_dates_unadjusted)
    for i in range(len(boundaries) - 1):
        if boundaries[i] <= settlement < boundaries[i + 1]:
            return boundaries[i], boundaries[i + 1]
    return boundaries[-2], boundaries[-1]
