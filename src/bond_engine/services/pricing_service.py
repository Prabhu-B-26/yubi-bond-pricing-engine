"""Service layer: orchestrates validation, schedules, pricing, YTM, batch."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

from bond_engine.analytics.convexity import ConvexityResult, convexity_metrics
from bond_engine.analytics.duration import DurationResult, duration_metrics
from bond_engine.analytics.dv01 import DV01Result, dv01
from bond_engine.analytics.sensitivity import SensitivityReport, scenario_analysis
from bond_engine.domain.exceptions import ValidationError
from bond_engine.domain.models import Bond
from bond_engine.market_data.yield_curves import CurvePoint, YieldCurve, ZeroCurve
from bond_engine.pricing.bond_pricer import DiscountedCashFlow, PriceResult, price_bond
from bond_engine.pricing.yield_solver import YTMResult, solve_ytm
from bond_engine.schedules.cashflows import CashFlow, build_cashflows, accrued_interest
from bond_engine.schedules.generator import CouponSchedule, generate_schedule
from bond_engine.validation.input_validation import validate_bond, validate_yield


@dataclass(frozen=True)
class BondPriceResponse:
    price: PriceResult
    schedule: CouponSchedule
    cashflows: tuple[CashFlow, ...]


@dataclass(frozen=True)
class RiskReport:
    duration: DurationResult
    convexity: ConvexityResult
    dv01: DV01Result
    sensitivity: SensitivityReport


def _curve_from_points(points: Sequence[CurvePoint] | None) -> Optional[YieldCurve]:
    if points is None:
        return None
    return ZeroCurve(list(points))


def price_single(
    bond: Bond,
    annual_yield: Optional[float] = None,
    curve_points: Optional[Sequence[CurvePoint]] = None,
) -> BondPriceResponse:
    validate_bond(bond)
    if annual_yield is not None:
        validate_yield(annual_yield, "annual_yield")
    curve = _curve_from_points(curve_points)
    if annual_yield is None and curve is None:
        raise ValidationError("either annual_yield or curve_points must be provided")
    sched = generate_schedule(bond)
    result = price_bond(bond, annual_yield=annual_yield, curve=curve, schedule=sched)
    flows = tuple(build_cashflows(bond, sched))
    return BondPriceResponse(price=result, schedule=sched, cashflows=flows)


def price_batch(
    bonds: Sequence[Bond],
    annual_yield: Optional[float] = None,
    curve_points: Optional[Sequence[CurvePoint]] = None,
) -> list[BondPriceResponse]:
    return [price_single(b, annual_yield=annual_yield, curve_points=curve_points) for b in bonds]


def cashflows_only(bond: Bond) -> tuple[CouponSchedule, tuple[CashFlow, ...]]:
    validate_bond(bond)
    sched = generate_schedule(bond)
    return sched, tuple(build_cashflows(bond, sched))


def yield_to_maturity(
    bond: Bond,
    clean_price: Optional[float] = None,
    dirty_price: Optional[float] = None,
) -> YTMResult:
    validate_bond(bond)
    if clean_price is None and dirty_price is None:
        raise ValidationError("clean_price or dirty_price is required")
    if clean_price is not None:
        if not math.isfinite(clean_price) or clean_price <= 0:
            raise ValidationError("clean_price must be a positive finite number")
    if dirty_price is not None and (not math.isfinite(dirty_price) or dirty_price <= 0):
        raise ValidationError("dirty_price must be a positive finite number")
    return solve_ytm(bond, target_dirty_price=dirty_price, target_clean_price=clean_price)


def risk_metrics(bond: Bond, annual_yield: float, shocks_bp: Optional[list[float]] = None) -> RiskReport:
    validate_bond(bond)
    validate_yield(annual_yield, "annual_yield")
    sched = generate_schedule(bond)
    result = price_bond(bond, annual_yield=annual_yield, schedule=sched)
    dur = duration_metrics(bond, result)
    conv = convexity_metrics(bond, result, include_numerical=True)
    dv = dv01(bond, result)
    sens = scenario_analysis(bond, annual_yield, shocks_bp)
    # fill analytical dv01 into sensitivity report (frozen dataclass)
    sens = SensitivityReport(
        base_yield=sens.base_yield,
        base_dirty_price=sens.base_dirty_price,
        scenarios=sens.scenarios,
        analytical_dv01=dv.dv01,
        duration_estimate=dur.modified_duration,
    )
    return RiskReport(duration=dur, convexity=conv, dv01=dv, sensitivity=sens)
