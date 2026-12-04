"""Shared parsing helpers for CSV/JSON loaders."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
    DayCountConvention,
)
from bond_engine.domain.exceptions import DataLoadError


def parse_date(value: Any, field: str) -> date | None:
    if value is None:
        return None
    s = str(value).strip()
    if s == "" or s.lower() in {"none", "null", "nan"}:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    try:
        return date.fromisoformat(s)
    except ValueError as exc:
        raise DataLoadError(f"invalid date for {field}: {value!r}") from exc


def parse_float(value: Any, field: str, default: float | None = None) -> float:
    if value is None or str(value).strip() == "":
        if default is not None:
            return default
        raise DataLoadError(f"missing numeric value for {field}")
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise DataLoadError(f"invalid number for {field}: {value!r}") from exc


def parse_enum(cls, value: Any, field: str, default=None):
    if value is None or str(value).strip() == "":
        if default is not None:
            return default
        raise DataLoadError(f"missing value for {field}")
    s = str(value).strip()
    for member in cls:
        if member.value.lower() == s.lower() or member.name.lower() == s.lower():
            return member
    raise DataLoadError(f"invalid {field}: {value!r}")


def parse_frequency(value: Any) -> CouponFrequency:
    f = parse_float(value, "coupon_frequency")
    if f != int(f):
        raise DataLoadError("coupon_frequency must be an integer")
    try:
        return CouponFrequency(int(f))
    except ValueError as exc:
        raise DataLoadError(f"invalid coupon_frequency: {value!r}") from exc
