"""CSV loaders for bonds, market curves, and demand observations."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from bond_engine.analytics.elasticity import DemandObservation
from bond_engine.data_loader.parsing import (
    parse_date,
    parse_enum,
    parse_frequency,
    parse_float,
)
from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    parse_day_count,
)
from bond_engine.domain.exceptions import DataLoadError
from bond_engine.domain.models import Bond, normalize_coupon_rate
from bond_engine.market_data.yield_curves import CurvePoint


def _rows(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        raise DataLoadError(f"file not found: {p}")
    try:
        df = pd.read_csv(p)
    except Exception as exc:
        raise DataLoadError(f"failed to read CSV {p}: {exc}") from exc
    return df.to_dict(orient="records")


def bond_from_mapping(m: dict[str, Any]) -> Bond:
    """Build a Bond from a flat mapping (CSV row or JSON object)."""
    get = lambda k, d=None: m.get(k, d)
    return Bond(
        bond_id=str(get("bond_id") or get("id") or get("bondId") or ""),
        face_value=parse_float(get("face_value", 100.0), "face_value", 100.0),
        coupon_rate=_coupon_rate(get("coupon_rate", 0.0)),
        issue_date=parse_date(get("issue_date"), "issue_date") or _require(get("issue_date"), "issue_date"),
        settlement_date=parse_date(get("settlement_date"), "settlement_date"),
        maturity_date=parse_date(get("maturity_date"), "maturity_date") or _require(get("maturity_date"), "maturity_date"),
        coupon_frequency=parse_frequency(get("coupon_frequency", 2)),
        day_count=_parse_day_count_safe(get("day_count", "ACT/ACT ISDA")),
        business_day_convention=parse_enum(
            BusinessDayConvention, get("business_day_convention", "Modified Following"),
            BusinessDayConvention.MODIFIED_FOLLOWING,
        ),
        calendar=parse_enum(CalendarName, get("calendar", "WeekendsOnly"), CalendarName.WEEKENDS_ONLY),
        first_coupon_date=parse_date(get("first_coupon_date"), "first_coupon_date"),
        last_coupon_date=parse_date(get("last_coupon_date"), "last_coupon_date"),
        currency=str(get("currency", "USD")),
        bond_type=parse_enum(BondType, get("bond_type", "FixedRate"), BondType.FIXED_RATE),
    )


def _coupon_rate(value):
    """Parse coupon_rate accepting decimals, percents, and '5%' strings."""
    if isinstance(value, str) and value.strip().endswith("%"):
        try:
            return normalize_coupon_rate(value)
        except ValueError as exc:
            raise DataLoadError(str(exc)) from exc
    return normalize_coupon_rate(parse_float(value, "coupon_rate", 0.0))


def _parse_day_count_safe(value):
    if value is None or str(value).strip() == "":
        return parse_day_count("ACT/ACT ISDA")
    try:
        return parse_day_count(value)
    except ValueError as exc:
        raise DataLoadError(str(exc)) from exc


def _require(value: Any, field: str):
    if value is None or str(value).strip() == "":
        raise DataLoadError(f"missing required field: {field}")
    raise DataLoadError(f"unreachable")


def load_bonds_csv(path: str | Path) -> list[Bond]:
    bonds = []
    for i, row in enumerate(_rows(path)):
        try:
            bonds.append(bond_from_mapping(row))
        except DataLoadError as exc:
            raise DataLoadError(f"row {i + 1}: {exc}") from exc
    return bonds


def load_curve_csv(path: str | Path) -> list[CurvePoint]:
    """CSV columns: tenor_years, zero_rate (or rate)."""
    points = []
    for i, row in enumerate(_rows(path)):
        try:
            tenor = parse_float(row.get("tenor_years", row.get("tenor")), "tenor_years")
            rate = parse_float(row.get("zero_rate", row.get("rate")), "zero_rate")
            points.append(CurvePoint(tenor, rate))
        except DataLoadError as exc:
            raise DataLoadError(f"row {i + 1}: {exc}") from exc
    return points


def load_demand_csv(path: str | Path) -> list[DemandObservation]:
    """CSV columns: price, quantity, label(optional)."""
    obs = []
    for i, row in enumerate(_rows(path)):
        try:
            obs.append(
                DemandObservation(
                    price=parse_float(row.get("price"), "price"),
                    quantity=parse_float(row.get("quantity"), "quantity"),
                    label=str(row.get("label", row.get("date", ""))),
                )
            )
        except DataLoadError as exc:
            raise DataLoadError(f"row {i + 1}: {exc}") from exc
    return obs
