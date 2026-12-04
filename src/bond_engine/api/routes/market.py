"""Market curve and analytics endpoints."""

from __future__ import annotations

import math

from fastapi import APIRouter, HTTPException, UploadFile, File

from bond_engine.analytics.elasticity import DemandObservation
from bond_engine.api.schemas.bond import CurveRequest, ElasticityRequest
from bond_engine.domain.exceptions import BondEngineError, DataLoadError, MarketDataError
from bond_engine.market_data.yield_curves import ZeroCurve
from bond_engine.services import analytics_service

router = APIRouter(prefix="/api/v1", tags=["market", "analytics"])


@router.post("/market-curves")
def market_curve_endpoint(req: CurveRequest):
    """Validate a zero curve and optionally return discount factors."""
    try:
        points = [(p.tenor_years, p.zero_rate) for p in req.points]
        curve = ZeroCurve.from_pairs(points)
        out = {
            "kind": "zero",
            "num_tenors": len(curve.tenors),
            "tenors": curve.tenors,
            "rates": curve.rates,
        }
        if req.times:
            out["discount_factors"] = [
                {"t": t, "df": curve.discount_factor(t), "zero_rate": curve.zero_rate(t)}
                for t in req.times
            ]
        return out
    except (MarketDataError, BondEngineError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/analytics/elasticity")
def elasticity_endpoint(req: ElasticityRequest):
    try:
        obs = [
            DemandObservation(price=o.price, quantity=o.quantity, label=o.label)
            for o in req.observations
        ]
        res = analytics_service.elasticity_report(obs, method=req.method)
        return {
            "method": res.method,
            "elasticity": res.elasticity,
            "observations_used": res.observations_used,
            "r_squared": res.r_squared,
            "standard_error": res.standard_error,
            "assumptions": list(res.assumptions),
        }
    except BondEngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/data/upload")
async def data_upload(file: UploadFile = File(...)):
    """Upload a CSV/JSON file of bonds, a curve, or demand observations.

    `kind` is inferred from filename/content; returns parsed records.
    """
    try:
        content = await file.read()
        if len(content) > 5_000_000:
            raise HTTPException(status_code=413, detail="file too large (max 5MB)")
        name = (file.filename or "").lower()
        text = content.decode("utf-8-sig", errors="replace")

        import csv, io, json as _json
        import pandas as pd

        from bond_engine.data_loader.csv_loader import bond_from_mapping, load_demand_csv, load_curve_csv
        from bond_engine.data_loader.json_loader import load_bonds_json, load_curve_json, load_demand_json
        import tempfile, os

        suffix = ".json" if name.endswith(".json") or text.lstrip().startswith(("[", "{")) else ".csv"
        with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
            tmp.write(text)
            tmp_path = tmp.name
        try:
            # Detect content type
            lower = text.lower()
            is_demand = ("quantity" in lower and "price" in lower and "coupon" not in lower and "maturity" not in lower)
            is_curve = ("tenor" in lower and ("zero_rate" in lower or "rate" in lower) and "coupon" not in lower)

            if suffix == ".json":
                try:
                    payload = _json.loads(text)
                except Exception:
                    payload = None
                if isinstance(payload, dict) and "observations" in payload:
                    obs = load_demand_json(tmp_path)
                    return {"kind": "demand", "count": len(obs),
                            "observations": [{"price": o.price, "quantity": o.quantity, "label": o.label} for o in obs]}
                if isinstance(payload, dict) and "points" in payload:
                    pts = load_curve_json(tmp_path)
                    return {"kind": "curve", "count": len(pts),
                            "points": [{"tenor_years": p.tenor_years, "zero_rate": p.zero_rate} for p in pts]}
                bonds = load_bonds_json(tmp_path)
                return {"kind": "bonds", "count": len(bonds),
                        "bonds": [{"bond_id": b.bond_id, "coupon_rate": b.coupon_rate,
                                   "maturity_date": b.maturity_date.isoformat() if b.maturity_date else None}
                                  for b in bonds]}
            else:
                if is_demand:
                    obs = load_demand_csv(tmp_path)
                    return {"kind": "demand", "count": len(obs),
                            "observations": [{"price": o.price, "quantity": o.quantity, "label": o.label} for o in obs]}
                if is_curve:
                    pts = load_curve_csv(tmp_path)
                    return {"kind": "curve", "count": len(pts),
                            "points": [{"tenor_years": p.tenor_years, "zero_rate": p.zero_rate} for p in pts]}
                bonds = []
                for row in csv.DictReader(io.StringIO(text)):
                    bonds.append(bond_from_mapping(row))
                return {"kind": "bonds", "count": len(bonds),
                        "bonds": [{"bond_id": b.bond_id, "coupon_rate": b.coupon_rate,
                                   "maturity_date": b.maturity_date.isoformat() if b.maturity_date else None}
                                  for b in bonds]}
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    except HTTPException:
        raise
    except (DataLoadError, BondEngineError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"could not parse upload: {exc}")
