"""Interpolation helpers for yield curves.

Policy: linear interpolation on zero rates between adjacent tenors.
Extrapolation: flat extrapolation of the nearest endpoint rate (documented,
conservative choice). Tenors are expressed in years.
"""

from __future__ import annotations

from bisect import bisect_left

import numpy as np

from bond_engine.domain.exceptions import MarketDataError


def linear_interp(x: float, xs: list[float], ys: list[float]) -> float:
    """Linear interpolation with flat endpoint extrapolation."""
    if not xs:
        raise MarketDataError("empty interpolation grid")
    n = len(xs)
    if x <= xs[0]:
        return float(ys[0])
    if x >= xs[-1]:
        return float(ys[-1])
    i = bisect_left(xs, x)
    x0, x1 = xs[i - 1], xs[i]
    y0, y1 = ys[i - 1], ys[i]
    if x1 == x0:
        return float(y0)
    w = (x - x0) / (x1 - x0)
    return float(y0 + w * (y1 - y0))


def validate_curve_tenors(tenors: list[float]) -> None:
    """Ensure tenors are finite, non-negative, strictly increasing."""
    if not tenors:
        raise MarketDataError("yield curve has no tenors")
    arr = np.asarray(tenors, dtype=float)
    if not np.all(np.isfinite(arr)):
        raise MarketDataError("yield curve tenors contain NaN or infinite values")
    if np.any(arr < 0):
        raise MarketDataError("yield curve tenors must be non-negative")
    if np.any(np.diff(arr) <= 0):
        raise MarketDataError("yield curve tenors must be strictly increasing")
