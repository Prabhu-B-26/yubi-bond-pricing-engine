"""Bond pricing, cash-flow, YTM, and risk endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from bond_engine.api.routes.common import (
    serialize_cashflow,
    serialize_price,
    serialize_risk,
    serialize_schedule,
    spec_to_bond,
)
from bond_engine.api.schemas.bond import (
    BatchPriceRequest,
    BondSpec,
    CashflowsRequest,
    PriceRequest,
    RiskRequest,
    YTMRequest,
)
from bond_engine.domain.exceptions import BondEngineError
from bond_engine.market_data.yield_curves import CurvePoint
from bond_engine.services import analytics_service, pricing_service

router = APIRouter(prefix="/api/v1", tags=["bonds"])


def _curve_points(req) -> list[CurvePoint] | None:
    if req.curve is None:
        return None
    if req.curve.kind == "constant":
        if req.curve.yield_ is None:
            raise HTTPException(status_code=422, detail="constant curve requires 'yield'")
        return None  # handled via yield_
    if req.curve.kind == "zero":
        if not req.curve.points:
            raise HTTPException(status_code=422, detail="zero curve requires 'points'")
        return [CurvePoint(p.tenor_years, p.zero_rate) for p in req.curve.points]
    raise HTTPException(status_code=422, detail=f"unknown curve kind {req.curve.kind}")


def _resolve_yield_and_curve(req) -> tuple[float | None, list[CurvePoint] | None]:
    y = req.yield_
    pts = _curve_points(req)
    if req.curve is not None and req.curve.kind == "constant":
        y = req.curve.yield_
    if pts is not None:
        y = None  # curve takes precedence when both are supplied
    if y is None and pts is None:
        raise HTTPException(status_code=422, detail="either 'yield' or a 'curve' must be provided")
    return y, pts


@router.post("/bonds/price")
def price_bond_endpoint(req: PriceRequest):
    try:
        bond = spec_to_bond(req.bond)
        y, pts = _resolve_yield_and_curve(req)
        resp = pricing_service.price_single(bond, annual_yield=y, curve_points=pts)
        return serialize_price(resp.price)
    except (BondEngineError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/bonds/batch-price")
def batch_price_endpoint(req: BatchPriceRequest):
    """Price a batch of bonds.

    Each bond is priced independently: domain-level failures are collected
    per record in `errors` instead of failing the whole request. Schema-level
    (pydantic) failures still reject the request with 422.
    """
    import time

    t0 = time.perf_counter()
    y, pts = _resolve_yield_and_curve(req)
    results = []
    errors = []
    for idx, spec in enumerate(req.bonds):
        try:
            bond = spec_to_bond(spec)
            resp = pricing_service.price_single(bond, annual_yield=y, curve_points=pts)
            p = resp.price
            results.append(
                {
                    "bond_id": p.bond_id,
                    "clean_price": round(p.clean_price, 10),
                    "dirty_price": round(p.dirty_price, 10),
                    "accrued_interest": round(p.accrued_interest, 10),
                    "yield_used": p.yield_used,
                    "num_cashflows": p.num_cashflows,
                }
            )
        except (BondEngineError, ValueError) as exc:
            errors.append({"index": idx, "bond_id": spec.bond_id, "error": str(exc)})
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "total": len(req.bonds),
        "count": len(results),
        "succeeded": len(results),
        "failed": len(errors),
        "elapsed_ms": round(elapsed_ms, 3),
        "results": results,
        "errors": errors,
    }


@router.post("/bonds/cashflows")
def cashflows_endpoint(req: CashflowsRequest):
    try:
        bond = spec_to_bond(req.bond)
        sched, flows = pricing_service.cashflows_only(bond)
        return {
            "schedule": serialize_schedule(sched),
            "cashflows": [serialize_cashflow(cf) for cf in flows],
        }
    except (BondEngineError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/bonds/yield-to-maturity")
def ytm_endpoint(req: YTMRequest):
    try:
        bond = spec_to_bond(req.bond)
        res = pricing_service.yield_to_maturity(
            bond, clean_price=req.clean_price, dirty_price=req.dirty_price
        )
        return {
            "bond_id": res.bond_id,
            "yield_to_maturity": res.yield_to_maturity,
            "target_dirty_price": res.target_dirty_price,
            "achieved_dirty_price": res.achieved_dirty_price,
            "price_error": res.price_error,
            "converged": res.converged,
            "clean_price_at_yield": res.clean_price_at_yield,
            "accrued_interest": res.accrued_interest,
        }
    except (BondEngineError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/bonds/risk")
def risk_endpoint(req: RiskRequest):
    try:
        bond = spec_to_bond(req.bond)
        report = pricing_service.risk_metrics(bond, req.yield_, req.shocks_bp)
        return serialize_risk(report)
    except (BondEngineError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
