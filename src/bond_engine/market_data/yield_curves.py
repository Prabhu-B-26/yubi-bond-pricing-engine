"""Yield curve representations and discount-factor computation.

Two curve flavours are supported:

1. ConstantYieldCurve - a single annualized yield used with periodic
   compounding at the bond's coupon frequency.
2. ZeroCurve - a set of (tenor_years, zero_rate) points. Zero rates are
   continuously compounded: DF(t) = exp(-r(t) * t), where r(t) is obtained
   by linear interpolation on the zero rates with flat extrapolation.

All rates are decimals (0.05 = 5%). Times are in years measured with the
bond's day-count convention from the settlement date.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np

from bond_engine.domain.exceptions import MarketDataError, ValidationError
from bond_engine.market_data.interpolation import linear_interp, validate_curve_tenors


@dataclass(frozen=True)
class CurvePoint:
    tenor_years: float
    zero_rate: float  # continuously compounded decimal


class YieldCurve:
    """Abstract yield curve interface."""

    def discount_factor(self, t_years: float) -> float:
        raise NotImplementedError

    def zero_rate(self, t_years: float) -> float:
        raise NotImplementedError


class ConstantYieldCurve(YieldCurve):
    """Flat yield curve. `rate` is the annualized yield to maturity-style
    rate; discounting uses periodic compounding handled by the pricer, so
    this curve exposes discount factors under continuous compounding only
    when used through `ZeroCurve`. For constant-yield pricing the pricer
    uses `periodic_discount_factor` instead."""

    def __init__(self, annual_yield: float):
        if not math.isfinite(annual_yield):
            raise ValidationError("yield must be finite")
        self.annual_yield = float(annual_yield)

    def zero_rate(self, t_years: float) -> float:
        # continuously compounded equivalent of the flat yield
        return self.annual_yield

    def discount_factor(self, t_years: float, frequency: int = 1) -> float:
        # periodic compounding consistent with bond coupon frequency
        r = self.annual_yield / frequency
        periods = t_years * frequency
        if periods < 0:
            raise ValidationError("negative time to cash flow")
        return (1.0 + r) ** (-periods)


class ZeroCurve(YieldCurve):
    """Zero-coupon yield curve with linear interpolation on zero rates."""

    def __init__(self, points: Sequence[CurvePoint]):
        if not points:
            raise MarketDataError("yield curve requires at least one point")
        tenors = [p.tenor_years for p in points]
        rates = [p.zero_rate for p in points]
        validate_curve_tenors(tenors)
        arr = np.asarray(rates, dtype=float)
        if not np.all(np.isfinite(arr)):
            raise MarketDataError("zero rates contain NaN or infinite values")
        # zero rates may be negative (valid mathematically) but bound them
        if np.any(arr < -0.99) or np.any(arr > 1.0):
            raise MarketDataError("zero rates outside supported range [-0.99, 1.0]")
        order = np.argsort(tenors)
        self._tenors = [float(tenors[i]) for i in order]
        self._rates = [float(rates[i]) for i in order]

    @classmethod
    def from_pairs(cls, pairs: Sequence[tuple[float, float]]) -> "ZeroCurve":
        return cls([CurvePoint(t, r) for t, r in pairs])

    @property
    def tenors(self) -> list[float]:
        return list(self._tenors)

    @property
    def rates(self) -> list[float]:
        return list(self._rates)

    def zero_rate(self, t_years: float) -> float:
        if t_years < 0:
            raise ValidationError("negative time to cash flow")
        return linear_interp(t_years, self._tenors, self._rates)

    def discount_factor(self, t_years: float) -> float:
        r = self.zero_rate(t_years)
        return math.exp(-r * t_years)

    def df_table(self, times: Sequence[float]) -> list[float]:
        return [self.discount_factor(float(t)) for t in times]


def build_curve(kind: str, **kwargs) -> YieldCurve:
    """Factory used by services/API."""
    if kind == "constant":
        return ConstantYieldCurve(kwargs["yield"])
    if kind == "zero":
        points = kwargs.get("points")
        if points is None:
            raise ValidationError("zero curve requires 'points'")
        return ZeroCurve([CurvePoint(*p) if not isinstance(p, CurvePoint) else p for p in points])
    raise ValidationError(f"unknown curve kind: {kind}")
