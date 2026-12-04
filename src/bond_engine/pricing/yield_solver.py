"""Yield-to-maturity solver using Brent's method (scipy.optimize.brentq)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from scipy.optimize import brentq

from bond_engine.domain.exceptions import ConvergenceError, PricingError, ValidationError
from bond_engine.domain.models import Bond
from bond_engine.pricing.bond_pricer import PriceResult, price_bond
from bond_engine.schedules.generator import CouponSchedule, generate_schedule


@dataclass(frozen=True)
class YTMResult:
    bond_id: str
    yield_to_maturity: float      # annualized decimal yield
    target_dirty_price: float     # per 100 face
    achieved_dirty_price: float   # per 100 face
    price_error: float            # |achieved - target|
    converged: bool
    iterations: int
    clean_price_at_yield: float
    accrued_interest: float


def solve_ytm(
    bond: Bond,
    target_dirty_price: Optional[float] = None,
    target_clean_price: Optional[float] = None,
    schedule: Optional[CouponSchedule] = None,
    xtol: float = 1e-10,
    rtol: float = 1e-12,
    maxiter: int = 200,
) -> YTMResult:
    """Solve for the annualized yield that reproduces `target_dirty_price`.

    Exactly one of target_dirty_price / target_clean_price semantics:
    if target_clean_price is provided, dirty target = clean + accrued.
    """
    if target_dirty_price is None and target_clean_price is None:
        raise ValidationError("a target price must be provided")
    if not math.isfinite(target_dirty_price if target_dirty_price is not None else target_clean_price):
        raise ValidationError("target price must be finite")

    sched = schedule or generate_schedule(bond)

    # Determine dirty target
    if target_clean_price is not None:
        # need accrued to convert; compute once via a dummy price at y=0
        probe = price_bond(bond, annual_yield=0.0, schedule=sched)
        dirty_target = target_clean_price + probe.accrued_interest
    else:
        dirty_target = float(target_dirty_price)  # type: ignore[arg-type]

    if dirty_target <= 0:
        raise ValidationError("target dirty price must be positive")

    def f(y: float) -> float:
        return price_bond(bond, annual_yield=y, schedule=sched).dirty_price - dirty_target

    # Bracket the root. Price is monotonically decreasing in yield for
    # positive-cash-flow bonds, so f is monotonic.
    lo, hi = -0.5, 1.0
    flo, fhi = f(lo), f(hi)
    # expand hi if needed
    expand = 0
    while flo * fhi > 0 and expand < 20:
        if abs(flo) < abs(fhi):
            lo -= 0.25
            flo = f(lo)
        else:
            hi += 0.5
            fhi = f(hi)
        expand += 1
    if flo * fhi > 0:
        raise ConvergenceError(
            f"could not bracket a yield root for target dirty price "
            f"{dirty_target:.6f} (f({lo:.4f})={flo:.6f}, f({hi:.4f})={fhi:.6f})"
        )

    try:
        ytm = brentq(f, lo, hi, xtol=xtol, rtol=rtol, maxiter=maxiter)
    except Exception as exc:  # brentq raises RuntimeError on non-convergence
        raise ConvergenceError(f"YTM solver failed to converge: {exc}") from exc

    result = price_bond(bond, annual_yield=ytm, schedule=sched)
    err = abs(result.dirty_price - dirty_target)
    if err > 1e-6:
        raise ConvergenceError(
            f"YTM solver converged but price error {err:.3e} exceeds tolerance"
        )

    return YTMResult(
        bond_id=bond.bond_id,
        yield_to_maturity=float(ytm),
        target_dirty_price=dirty_target,
        achieved_dirty_price=result.dirty_price,
        price_error=err,
        converged=True,
        iterations=expand,
        clean_price_at_yield=result.clean_price,
        accrued_interest=result.accrued_interest,
    )
