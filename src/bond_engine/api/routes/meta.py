"""Health and metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
    DayCountConvention,
)

router = APIRouter(tags=["meta"])


@router.get("/health")
def health():
    return {"status": "ok", "service": "bond-engine"}


@router.get("/api/v1/conventions")
def conventions():
    return {
        "day_count": [d.value for d in DayCountConvention],
        "coupon_frequency": [f.value for f in CouponFrequency],
        "business_day_convention": [b.value for b in BusinessDayConvention],
        "calendar": [c.value for c in CalendarName],
        "bond_type_supported": ["FixedRate", "ZeroCoupon"],
        "bond_type_rejected": ["FloatingRate", "Callable", "Puttable"],
        "price_basis": "percent_of_par (per 100 units of face value)",
    }
