"""Pydantic request/response schemas for the REST API."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class BondSpec(BaseModel):
    bond_id: str = Field(..., min_length=1)
    face_value: float = Field(100.0, gt=0)
    coupon_rate: float = Field(
        0.0, ge=0, le=100.0,
        description="Annual coupon rate. Decimal fraction (0.05) or percent (5.0); "
        "values > 1 are divided by 100. Strings like '5%' also accepted via loaders.",
    )
    issue_date: date
    settlement_date: Optional[date] = None
    maturity_date: date
    coupon_frequency: int = Field(2, description="coupons per year: 1,2,4,12")
    day_count: str = "ACT/ACT ISDA"
    business_day_convention: str = "Modified Following"
    calendar: str = "WeekendsOnly"
    first_coupon_date: Optional[date] = None
    last_coupon_date: Optional[date] = None
    currency: str = "USD"
    bond_type: str = "FixedRate"


class CurvePointIn(BaseModel):
    tenor_years: float = Field(..., ge=0)
    zero_rate: float


class CurveSpec(BaseModel):
    kind: Literal["constant", "zero"] = "constant"
    yield_: Optional[float] = Field(None, alias="yield", description="annualized yield (decimal)")
    points: Optional[list[CurvePointIn]] = None

    model_config = {"populate_by_name": True}


class PriceRequest(BaseModel):
    bond: BondSpec
    yield_: Optional[float] = Field(None, alias="yield")
    curve: Optional[CurveSpec] = None

    model_config = {"populate_by_name": True}


class BatchPriceRequest(BaseModel):
    bonds: list[BondSpec] = Field(..., min_length=1, max_length=500)
    yield_: Optional[float] = Field(None, alias="yield")
    curve: Optional[CurveSpec] = None

    model_config = {"populate_by_name": True}


class YTMRequest(BaseModel):
    bond: BondSpec
    clean_price: Optional[float] = Field(None, gt=0)
    dirty_price: Optional[float] = Field(None, gt=0)


class RiskRequest(BaseModel):
    bond: BondSpec
    yield_: float = Field(..., alias="yield")
    shocks_bp: Optional[list[float]] = None

    model_config = {"populate_by_name": True}


class CurveRequest(BaseModel):
    points: list[CurvePointIn] = Field(..., min_length=1)
    times: Optional[list[float]] = None


class ObservationIn(BaseModel):
    price: float = Field(..., gt=0)
    quantity: float = Field(..., gt=0)
    label: str = ""


class ElasticityRequest(BaseModel):
    observations: list[ObservationIn] = Field(..., min_length=2)
    method: str = "auto"


class CashflowsRequest(BaseModel):
    bond: BondSpec
