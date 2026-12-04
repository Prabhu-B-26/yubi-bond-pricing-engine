"""Convexity analytics.

Convexity (in years^2) is computed analytically from discounted cash flows:

    C = sum(t_i^2 * PV_i) / (P * (1 + y/f)^2)

where t_i is time in years. A numerical convexity (bump-and-reprice) is
provided for cross-validation.
"""

from __future__ import annotations

from dataclasses import dataclass

from bond_engine.domain.models import Bond
from bond_engine.pricing.bond_pricer import PriceResult, price_bond


@dataclass(frozen=True)
class ConvexityResult:
    convexity: float            # years^2 (price-based, per unit yield change)
    convexity_per_100: float    # same scale; kept for API clarity
    numerical_convexity: float | None
    yield_used: float


def analytical_convexity(bond: Bond, result: PriceResult) -> float:
    """Convexity w.r.t. the annual yield, consistent with numerical bumping.

    For DF(s) = (1 + y/f)^(-s) with s measured in coupon periods:
        d2DF/dy2 = s(s+1) * DF / (f^2 * (1 + y/f)^2)
    so  C = sum_i s_i(s_i+1) PV_i / (P * f^2 * (1 + y/f)^2).
    """
    y = result.yield_used
    if y is None:
        return float("nan")
    freq = bond.coupon_frequency.periods_per_year
    denom_factor = freq * freq * (1.0 + y / freq) ** 2
    total_pv = sum(cf.present_value for cf in result.cashflows)
    numer = sum(
        cf.time_periods * (cf.time_periods + 1.0) * cf.present_value
        for cf in result.cashflows
    )
    if total_pv <= 0 or denom_factor <= 0:
        return 0.0
    return numer / (total_pv * denom_factor)


def numerical_convexity(
    bond: Bond,
    result: PriceResult,
    bump: float = 1e-4,
) -> float:
    """Convexity via central finite differences on dirty price (per 100)."""
    y = result.yield_used
    if y is None:
        return float("nan")
    p_up = price_bond(bond, annual_yield=y + bump).dirty_price
    p_dn = price_bond(bond, annual_yield=y - bump).dirty_price
    p0 = result.dirty_price
    return (p_up + p_dn - 2.0 * p0) / (p0 * bump * bump)


def convexity_metrics(
    bond: Bond,
    result: PriceResult,
    include_numerical: bool = True,
) -> ConvexityResult:
    c = analytical_convexity(bond, result)
    num = numerical_convexity(bond, result) if include_numerical else None
    return ConvexityResult(
        convexity=c,
        convexity_per_100=c,
        numerical_convexity=num,
        yield_used=result.yield_used or 0.0,
    )
