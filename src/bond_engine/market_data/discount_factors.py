"""Discount-factor helpers shared by pricers."""

from __future__ import annotations

import math

from bond_engine.domain.enums import CouponFrequency
from bond_engine.domain.exceptions import ValidationError
from bond_engine.market_data.yield_curves import ConstantYieldCurve, YieldCurve


def periodic_discount_factor(
    annual_yield: float,
    periods_remaining_fractional: float,
    frequency: int,
) -> float:
    """DF = (1 + y/f)^(-t) where t is time measured in coupon periods.

    This is the standard street convention for fixed-coupon bonds quoted on
    a yield basis: the yield is annualized and compounded `frequency` times
    per year.
    """
    if frequency <= 0:
        raise ValidationError("frequency must be positive")
    r = annual_yield / frequency
    base = 1.0 + r
    if base <= 0:
        raise ValidationError(
            f"periodic rate {r} implies non-positive base {base}; "
            "yield below -frequency*100% is not supported"
        )
    return base ** (-periods_remaining_fractional)


def curve_discount_factor(curve: YieldCurve, t_years: float) -> float:
    return curve.discount_factor(t_years)


def validate_finite(*values: float, context: str = "value") -> None:
    for v in values:
        if not math.isfinite(v):
            raise ValidationError(f"{context} must be finite, got {v}")
