"""JSON loaders for bonds, curves, demand observations, and edge cases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bond_engine.analytics.elasticity import DemandObservation
from bond_engine.data_loader.csv_loader import bond_from_mapping
from bond_engine.data_loader.parsing import parse_float
from bond_engine.domain.exceptions import DataLoadError
from bond_engine.domain.models import Bond
from bond_engine.market_data.yield_curves import CurvePoint


def _load(path: str | Path) -> Any:
    p = Path(path)
    if not p.exists():
        raise DataLoadError(f"file not found: {p}")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise DataLoadError(f"invalid JSON in {p}: {exc}") from exc


def _bond_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        if "bonds" in payload:
            payload = payload["bonds"]
        else:
            payload = [payload]
    if not isinstance(payload, list):
        raise DataLoadError("expected a list of bond objects or {'bonds': [...]}")
    return payload


def load_bonds_json(path: str | Path) -> list[Bond]:
    bonds = []
    for i, item in enumerate(_bond_list(_load(path))):
        if not isinstance(item, dict):
            raise DataLoadError(f"bond entry {i} is not an object")
        try:
            bonds.append(bond_from_mapping(item))
        except DataLoadError as exc:
            raise DataLoadError(f"bond entry {i}: {exc}") from exc
    return bonds


def load_curve_json(path: str | Path) -> list[CurvePoint]:
    payload = _load(path)
    if isinstance(payload, dict) and "points" in payload:
        payload = payload["points"]
    if not isinstance(payload, list):
        raise DataLoadError("expected a list of [tenor, rate] pairs or {'points': [...]}")
    points = []
    for i, item in enumerate(payload):
        try:
            if isinstance(item, dict):
                tenor = parse_float(item.get("tenor_years", item.get("tenor")), "tenor_years")
                rate = parse_float(item.get("zero_rate", item.get("rate")), "zero_rate")
            else:
                tenor, rate = float(item[0]), float(item[1])
            points.append(CurvePoint(tenor, rate))
        except (DataLoadError, (TypeError, ValueError, IndexError)) as exc:
            raise DataLoadError(f"curve point {i}: {exc}") from exc
    return points


def load_demand_json(path: str | Path) -> list[DemandObservation]:
    payload = _load(path)
    if isinstance(payload, dict) and "observations" in payload:
        payload = payload["observations"]
    if not isinstance(payload, list):
        raise DataLoadError("expected a list of observations")
    obs = []
    for i, item in enumerate(payload):
        try:
            if isinstance(item, dict):
                obs.append(DemandObservation(
                    price=parse_float(item.get("price"), "price"),
                    quantity=parse_float(item.get("quantity"), "quantity"),
                    label=str(item.get("label", item.get("date", ""))),
                ))
            else:
                obs.append(DemandObservation(price=float(item[0]), quantity=float(item[1])))
        except (DataLoadError, (TypeError, ValueError, IndexError)) as exc:
            raise DataLoadError(f"observation {i}: {exc}") from exc
    return obs


def load_json(path: str | Path) -> Any:
    return _load(path)
