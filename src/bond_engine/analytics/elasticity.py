"""Price elasticity of demand.

Elasticity is a *market-demand* concept, independent of bond cash flows:

    Point elasticity:  E = (dQ/dP) * (P/Q)
    Arc elasticity:    E = (ΔQ/ΔP) * ((P1+P2)/(Q1+Q2))
    Regression:        log-log OLS of quantity on price when >= 3 obs.

This module only consumes (price, quantity) observation pairs supplied by
the caller. It never derives demand from yields or cash flows.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np

from bond_engine.domain.exceptions import ValidationError


@dataclass(frozen=True)
class DemandObservation:
    price: float
    quantity: float
    label: str = ""


@dataclass(frozen=True)
class ElasticityResult:
    method: str
    elasticity: float
    observations_used: int
    r_squared: float | None
    standard_error: float | None
    assumptions: tuple[str, ...]


def _validate_obs(obs: Sequence[DemandObservation]) -> list[DemandObservation]:
    clean: list[DemandObservation] = []
    for o in obs:
        if not (math.isfinite(o.price) and math.isfinite(o.quantity)):
            raise ValidationError("observations must be finite")
        if o.price <= 0 or o.quantity <= 0:
            raise ValidationError("price and quantity must be positive")
        clean.append(o)
    if len(clean) < 2:
        raise ValidationError("at least two observations are required")
    return clean


def point_elasticity(obs: Sequence[DemandObservation]) -> ElasticityResult:
    """Elasticity between the first two observations treated as a point pair."""
    clean = _validate_obs(obs)
    o1, o2 = clean[0], clean[1]
    p1, q1, p2, q2 = o1.price, o1.quantity, o2.price, o2.quantity
    if p1 == p2:
        raise ValidationError("point elasticity requires distinct prices")
    dq_dp = (q2 - q1) / (p2 - p1)
    # evaluate at midpoint for stability
    p_mid, q_mid = (p1 + p2) / 2.0, (q1 + q2) / 2.0
    e = dq_dp * (p_mid / q_mid)
    return ElasticityResult(
        method="point",
        elasticity=float(e),
        observations_used=2,
        r_squared=None,
        standard_error=None,
        assumptions=(
            "Linear demand between the two observations",
            "Elasticity evaluated at the midpoint (arc-style stabilization)",
        ),
    )


def arc_elasticity(obs: Sequence[DemandObservation]) -> ElasticityResult:
    """Midpoint arc elasticity between first and last observations."""
    clean = _validate_obs(obs)
    o1, o2 = clean[0], clean[-1]
    if o1.price == o2.price:
        raise ValidationError("arc elasticity requires distinct prices")
    pct_dq = (o2.quantity - o1.quantity) / ((o1.quantity + o2.quantity) / 2.0)
    pct_dp = (o2.price - o1.price) / ((o1.price + o2.price) / 2.0)
    if pct_dp == 0:
        raise ValidationError("arc elasticity undefined for zero price change")
    e = pct_dq / pct_dp
    return ElasticityResult(
        method="arc",
        elasticity=float(e),
        observations_used=len(clean),
        r_squared=None,
        standard_error=None,
        assumptions=(
            "Constant-elasticity (isoelastic) demand between endpoints",
            "Midpoint formula avoids division-by-zero for small changes",
        ),
    )


def regression_elasticity(obs: Sequence[DemandObservation]) -> ElasticityResult:
    """Log-log OLS: ln(Q) = a + b*ln(P) + eps; elasticity = b.

    Requires at least 3 observations and variance in both price and quantity.
    """
    clean = _validate_obs(obs)
    if len(clean) < 3:
        raise ValidationError("regression elasticity requires at least 3 observations")
    p = np.array([o.price for o in clean], dtype=float)
    q = np.array([o.quantity for o in clean], dtype=float)
    if np.all(p == p[0]) or np.all(q == q[0]):
        raise ValidationError("regression requires variation in price and quantity")
    x = np.log(p)
    y = np.log(q)
    n = len(x)
    xm, ym = x.mean(), y.mean()
    sxx = float(((x - xm) ** 2).sum())
    if sxx == 0:
        raise ValidationError("no price variation for regression")
    b = float(((x - xm) * (y - ym)).sum() / sxx)
    a = ym - b * xm
    yhat = a + b * x
    resid = y - yhat
    ss_res = float((resid**2).sum())
    ss_tot = float(((y - ym) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    se = math.sqrt(ss_res / (n - 2) / sxx) if n > 2 and ss_res > 0 else 0.0
    return ElasticityResult(
        method="log-log regression",
        elasticity=b,
        observations_used=n,
        r_squared=r2,
        standard_error=se,
        assumptions=(
            "Constant-elasticity demand: Q = A * P^elasticity",
            "Log-log OLS on observed (price, quantity) pairs",
            "Observations assumed to be market-clearing equilibrium points",
        ),
    )


def estimate_elasticity(
    obs: Sequence[DemandObservation],
    method: str = "auto",
) -> ElasticityResult:
    """Estimate elasticity. method: 'point' | 'arc' | 'regression' | 'auto'."""
    if method == "point":
        return point_elasticity(obs)
    if method == "arc":
        return arc_elasticity(obs)
    if method == "regression":
        return regression_elasticity(obs)
    if method == "auto":
        clean = _validate_obs(obs)
        if len(clean) >= 3:
            try:
                return regression_elasticity(clean)
            except ValidationError:
                pass
        if len(clean) == 2:
            return point_elasticity(clean)
        return arc_elasticity(clean)
    raise ValidationError(f"unknown elasticity method: {method}")
