"""DV01 - price sensitivity to a one-basis-point yield change.

Sign convention: DV01 = dirty_price(y) - dirty_price(y + 1bp).
A positive DV01 means the bond loses value when yields rise (the normal
case for positive-cash-flow bonds). Units: currency per 100 face value per
1bp parallel yield shift.
"""

from __future__ import annotations

from dataclasses import dataclass

from bond_engine.domain.models import Bond
from bond_engine.pricing.bond_pricer import PriceResult, price_bond


@dataclass(frozen=True)
class DV01Result:
    dv01: float                # per 100 face, per +1bp yield
    dv01_per_bp: float         # alias
    bump_bp: float
    price_down_1bp: float
    price_up_1bp: float
    yield_used: float


def dv01(
    bond: Bond,
    result: PriceResult,
    bump_bp: float = 1.0,
) -> DV01Result:
    y = result.yield_used
    if y is None:
        raise ValueError("DV01 requires constant-yield pricing")
    bump = bump_bp / 10_000.0
    p_up = price_bond(bond, annual_yield=y + bump).dirty_price    # yield up
    p_dn = price_bond(bond, annual_yield=y - bump).dirty_price    # yield down
    # central estimate is more accurate; reported DV01 uses the +1bp move
    dv = result.dirty_price - p_up
    return DV01Result(
        dv01=dv,
        dv01_per_bp=dv,
        bump_bp=bump_bp,
        price_down_1bp=p_dn,
        price_up_1bp=p_up,
        yield_used=y,
    )


def dv01_central(bond: Bond, result: PriceResult, bump_bp: float = 1.0) -> float:
    """Central-difference DV01: (P(y-b) - P(y+b)) / 2 per bp."""
    y = result.yield_used
    if y is None:
        raise ValueError("DV01 requires constant-yield pricing")
    bump = bump_bp / 10_000.0
    p_up = price_bond(bond, annual_yield=y + bump).dirty_price
    p_dn = price_bond(bond, annual_yield=y - bump).dirty_price
    return (p_dn - p_up) / 2.0
