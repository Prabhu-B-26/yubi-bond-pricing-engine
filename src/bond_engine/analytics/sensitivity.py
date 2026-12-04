"""Scenario / sensitivity analytics: yield shocks and repricing."""

from __future__ import annotations

from dataclasses import dataclass, field

from bond_engine.domain.models import Bond
from bond_engine.pricing.bond_pricer import price_bond


@dataclass(frozen=True)
class ScenarioResult:
    shock_bp: float
    shocked_yield: float
    dirty_price: float
    clean_price: float
    price_change: float          # vs base dirty price
    pct_change: float


@dataclass(frozen=True)
class SensitivityReport:
    base_yield: float
    base_dirty_price: float
    scenarios: tuple[ScenarioResult, ...]
    analytical_dv01: float
    duration_estimate: float     # modified duration * price approximation


def scenario_analysis(
    bond: Bond,
    base_yield: float,
    shocks_bp: list[float] | None = None,
) -> SensitivityReport:
    """Reprice the bond under parallel yield shocks (in bp)."""
    if shocks_bp is None:
        shocks_bp = [-200, -100, -50, -25, -10, -5, -1, 0, 1, 5, 10, 25, 50, 100, 200]
    base = price_bond(bond, annual_yield=base_yield)
    scenarios: list[ScenarioResult] = []
    for shock in shocks_bp:
        y = base_yield + shock / 10_000.0
        try:
            r = price_bond(bond, annual_yield=y)
            scenarios.append(
                ScenarioResult(
                    shock_bp=float(shock),
                    shocked_yield=y,
                    dirty_price=r.dirty_price,
                    clean_price=r.clean_price,
                    price_change=r.dirty_price - base.dirty_price,
                    pct_change=(r.dirty_price - base.dirty_price) / base.dirty_price,
                )
            )
        except Exception:
            continue
    return SensitivityReport(
        base_yield=base_yield,
        base_dirty_price=base.dirty_price,
        scenarios=tuple(scenarios),
        analytical_dv01=0.0,  # filled by service layer
        duration_estimate=0.0,
    )
