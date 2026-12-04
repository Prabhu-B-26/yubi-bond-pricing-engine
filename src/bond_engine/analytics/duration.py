"""Duration analytics: Macaulay and modified duration."""

from __future__ import annotations

from dataclasses import dataclass

from bond_engine.domain.models import Bond
from bond_engine.pricing.bond_pricer import PriceResult


@dataclass(frozen=True)
class DurationResult:
    macaulay_duration: float    # years
    modified_duration: float    # years
    frequency: int
    yield_used: float


def macaulay_duration(bond: Bond, result: PriceResult) -> float:
    """Macaulay duration in years, computed on discounted cash flows."""
    total_pv = sum(cf.present_value for cf in result.cashflows)
    if total_pv <= 0:
        return 0.0
    weighted = sum(cf.time_years * cf.present_value for cf in result.cashflows)
    return weighted / total_pv


def modified_duration(bond: Bond, result: PriceResult) -> float:
    freq = bond.coupon_frequency.periods_per_year
    y = result.yield_used or 0.0
    return macaulay_duration(bond, result) / (1.0 + y / freq)


def duration_metrics(bond: Bond, result: PriceResult) -> DurationResult:
    freq = bond.coupon_frequency.periods_per_year
    y = result.yield_used or 0.0
    mac = macaulay_duration(bond, result)
    return DurationResult(
        macaulay_duration=mac,
        modified_duration=mac / (1.0 + y / freq),
        frequency=freq,
        yield_used=y,
    )
