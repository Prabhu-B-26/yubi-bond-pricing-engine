"""Bond pricing engine.

Price convention: prices are reported per 100 units of face value
(percentage of par). Internally cash flows are computed on the bond's face
value and scaled by 100 / face_value.

Discounting modes:
  * constant yield  - DF(t) = (1 + y/f)^(-t_periods), where t_periods is the
                      time to the cash flow measured in coupon periods. This
                      is the standard street convention for yield-quoted
                      bonds. For zero-coupon bonds t_years is used with the
                      same periodic compounding.
  * yield curve     - DF(t) = exp(-r(t) * t) with r(t) linearly interpolated
                      on the curve's zero rates; t is in years measured in
                      coupon periods / frequency.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Optional, Sequence

from bond_engine.conventions.day_count import year_fraction
from bond_engine.domain.enums import DayCountConvention
from bond_engine.domain.exceptions import PricingError, ValidationError
from bond_engine.domain.models import Bond
from bond_engine.market_data.discount_factors import periodic_discount_factor
from bond_engine.market_data.yield_curves import YieldCurve, ZeroCurve
from bond_engine.schedules.cashflows import accrued_interest, build_cashflows
from bond_engine.schedules.generator import CouponSchedule, generate_schedule


@dataclass(frozen=True)
class DiscountedCashFlow:
    payment_date: date
    unadjusted_date: date
    amount: float            # currency units on face_value
    discount_factor: float
    present_value: float     # currency units on face_value
    time_periods: float      # time in coupon periods
    time_years: float


@dataclass(frozen=True)
class PriceResult:
    bond_id: str
    settlement_date: date
    dirty_price: float       # per 100 face
    clean_price: float       # per 100 face
    accrued_interest: float  # per 100 face
    cashflows: tuple[DiscountedCashFlow, ...]
    yield_used: Optional[float]
    curve_description: str
    face_value: float
    currency: str
    num_cashflows: int


def _enclosing_period(
    bond: Bond, schedule: CouponSchedule, settlement: date
) -> tuple[date, date]:
    """Return (prev_boundary, next_boundary) enclosing settlement."""
    boundaries = [bond.issue_date] + list(schedule.coupon_dates_unadjusted)
    # settlement on a coupon date belongs to the *following* period
    # (accrued = 0, next coupon is the one after settlement)
    for i in range(len(boundaries) - 1):
        if boundaries[i] <= settlement < boundaries[i + 1]:
            return boundaries[i], boundaries[i + 1]
    return boundaries[-2], boundaries[-1]


def _period_elapsed_fraction(
    bond: Bond, prev: date, nxt: date, settlement: date
) -> float:
    """Fraction of the current coupon period already elapsed at settlement."""
    if settlement <= prev:
        return 0.0
    if settlement >= nxt:
        return 1.0
    freq = bond.coupon_frequency.periods_per_year
    yf_full = year_fraction(
        bond.day_count, prev, nxt, frequency=freq,
        period_start=prev, period_end=nxt,
    )
    yf_el = year_fraction(
        bond.day_count, prev, settlement, frequency=freq,
        period_start=prev, period_end=nxt,
    )
    if yf_full <= 0:
        return 0.0
    return min(max(yf_el / yf_full, 0.0), 1.0)


def price_bond(
    bond: Bond,
    annual_yield: Optional[float] = None,
    curve: Optional[YieldCurve] = None,
    schedule: Optional[CouponSchedule] = None,
) -> PriceResult:
    """Price a bond. Exactly one of `annual_yield` or `curve` must be given."""
    if (annual_yield is None) == (curve is None):
        raise ValidationError("exactly one of annual_yield or curve must be provided")
    if annual_yield is not None and not math.isfinite(annual_yield):
        raise ValidationError("annual_yield must be finite")

    settlement = bond.effective_settlement()
    sched = schedule or generate_schedule(bond)
    flows = build_cashflows(bond, sched)

    freq = bond.coupon_frequency.periods_per_year
    scale = 100.0 / bond.face_value

    # accrued interest (currency units on face_value)
    accrued_ccy = accrued_interest(bond, sched, settlement)

    # Determine the current coupon period and the index (within the full
    # schedule) of the next coupon date after settlement.
    boundaries = [bond.issue_date] + list(sched.coupon_dates_unadjusted)
    prev_b, next_b = _enclosing_period(bond, sched, settlement)
    e = _period_elapsed_fraction(bond, prev_b, next_b, settlement)

    # index of next coupon date in the boundaries list
    try:
        next_idx = boundaries.index(next_b)
    except ValueError:
        next_idx = len(boundaries) - 1

    is_zero = bond.is_zero_coupon()
    # For zero-coupon bonds use a single effective period spanning the life.
    if is_zero:
        prev_b, next_b = bond.issue_date, sched.maturity
        yf_life = year_fraction(
            DayCountConvention.ACT_ACT_ISDA, prev_b, next_b
        )
        # fraction of remaining life
        rem_frac = (
            year_fraction(DayCountConvention.ACT_ACT_ISDA, settlement, next_b) / yf_life
            if yf_life > 0 else 0.0
        )
        e = 1.0 - min(max(rem_frac, 0.0), 1.0)

    discounted: list[DiscountedCashFlow] = []
    dirty_ccy = 0.0

    for flow in flows:
        if flow.unadjusted_date <= settlement:
            continue
        # find this flow's position relative to the next coupon boundary
        # flows are ordered; use the schedule index of its unadjusted date
        try:
            flow_idx = boundaries.index(flow.unadjusted_date)
        except ValueError:
            # maturity may equal last boundary; fallback to position search
            flow_idx = next_idx
            for j, b in enumerate(boundaries):
                if b == flow.unadjusted_date:
                    flow_idx = j
                    break
        periods_from_next = flow_idx - next_idx + 1  # >=1 for the next coupon
        t_periods = (periods_from_next - 1) + (1.0 - e)
        t_years = t_periods / freq if freq > 0 else t_periods

        if is_zero:
            # zero coupon: time in years from settlement to payment
            dc = bond.day_count
            if dc == DayCountConvention.ACT_ACT_ICMA:
                dc = DayCountConvention.ACT_ACT_ISDA
            t_years = year_fraction(dc, settlement, flow.unadjusted_date)
            t_periods = t_years * freq

        if annual_yield is not None:
            df = periodic_discount_factor(annual_yield, t_periods, freq)
        else:
            df = curve.discount_factor(t_years)  # type: ignore[union-attr]

        pv = flow.total_amount * df
        dirty_ccy += pv
        discounted.append(
            DiscountedCashFlow(
                payment_date=flow.payment_date,
                unadjusted_date=flow.unadjusted_date,
                amount=flow.total_amount,
                discount_factor=df,
                present_value=pv,
                time_periods=t_periods,
                time_years=t_years,
            )
        )

    if not discounted:
        raise PricingError("no future cash flows to discount")

    dirty = dirty_ccy * scale
    accrued = accrued_ccy * scale
    clean = dirty - accrued

    if not (math.isfinite(dirty) and math.isfinite(clean) and math.isfinite(accrued)):
        raise PricingError("pricing produced non-finite result")

    return PriceResult(
        bond_id=bond.bond_id,
        settlement_date=settlement,
        dirty_price=dirty,
        clean_price=clean,
        accrued_interest=accrued,
        cashflows=tuple(discounted),
        yield_used=annual_yield,
        curve_description=(
            f"constant yield {annual_yield:.6f}" if annual_yield is not None
            else f"zero curve ({len(curve.tenors)} tenors)"  # type: ignore[union-attr]
        ),
        face_value=bond.face_value,
        currency=bond.currency,
        num_cashflows=len(discounted),
    )
