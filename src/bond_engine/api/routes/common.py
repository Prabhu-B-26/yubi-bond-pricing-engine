"""Shared serialization helpers for API responses."""

from __future__ import annotations

from datetime import date
from typing import Any

from bond_engine.api.schemas.bond import BondSpec
from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
    parse_day_count,
)
from bond_engine.domain.models import Bond, normalize_coupon_rate
from bond_engine.market_data.yield_curves import CurvePoint, ZeroCurve
from bond_engine.pricing.bond_pricer import PriceResult
from bond_engine.schedules.cashflows import CashFlow
from bond_engine.schedules.generator import CouponSchedule, SchedulePeriod


def spec_to_bond(spec: BondSpec) -> Bond:
    return Bond(
        bond_id=spec.bond_id,
        face_value=spec.face_value,
        coupon_rate=normalize_coupon_rate(spec.coupon_rate),
        issue_date=spec.issue_date,
        settlement_date=spec.settlement_date,
        maturity_date=spec.maturity_date,
        coupon_frequency=CouponFrequency(spec.coupon_frequency),
        day_count=parse_day_count(spec.day_count),
        business_day_convention=BusinessDayConvention(spec.business_day_convention),
        calendar=CalendarName(spec.calendar),
        first_coupon_date=spec.first_coupon_date,
        last_coupon_date=spec.last_coupon_date,
        currency=spec.currency,
        bond_type=BondType(spec.bond_type),
    )


def serialize_price(r: PriceResult) -> dict[str, Any]:
    return {
        "bond_id": r.bond_id,
        "settlement_date": r.settlement_date.isoformat(),
        "currency": r.currency,
        "face_value": r.face_value,
        "price_basis": "percent_of_par",
        "dirty_price": round(r.dirty_price, 10),
        "clean_price": round(r.clean_price, 10),
        "accrued_interest": round(r.accrued_interest, 10),
        "yield_used": r.yield_used,
        "curve_description": r.curve_description,
        "num_cashflows": r.num_cashflows,
        "cashflows": [
            {
                "payment_date": cf.payment_date.isoformat(),
                "amount": round(cf.amount, 10),
                "discount_factor": round(cf.discount_factor, 12),
                "present_value": round(cf.present_value, 10),
                "time_years": round(cf.time_years, 10),
            }
            for cf in r.cashflows
        ],
    }


def serialize_schedule(sched: CouponSchedule) -> dict[str, Any]:
    return {
        "bond_id": sched.bond_id,
        "num_periods": len(sched.periods),
        "periods": [
            {
                "start": p.start.isoformat(),
                "end": p.end.isoformat(),
                "payment_date": p.payment_date.isoformat(),
                "is_first": p.is_first,
                "is_last": p.is_last,
            }
            for p in sched.periods
        ],
    }


def serialize_cashflow(cf: CashFlow) -> dict[str, Any]:
    return {
        "payment_date": cf.payment_date.isoformat(),
        "unadjusted_date": cf.unadjusted_date.isoformat(),
        "coupon_amount": round(cf.coupon_amount, 10),
        "principal_amount": round(cf.principal_amount, 10),
        "total_amount": round(cf.total_amount, 10),
        "period_start": cf.period_start.isoformat(),
        "period_end": cf.period_end.isoformat(),
        "accrual_fraction": round(cf.accrual_fraction, 12),
    }


def serialize_risk(report) -> dict[str, Any]:
    return {
        "duration": {
            "macaulay_duration": report.duration.macaulay_duration,
            "modified_duration": report.duration.modified_duration,
            "frequency": report.duration.frequency,
        },
        "convexity": {
            "convexity": report.convexity.convexity,
            "numerical_convexity": report.convexity.numerical_convexity,
        },
        "dv01": {
            "dv01_per_bp": report.dv01.dv01,
            "bump_bp": report.dv01.bump_bp,
        },
        "sensitivity": {
            "base_yield": report.sensitivity.base_yield,
            "base_dirty_price": report.sensitivity.base_dirty_price,
            "analytical_dv01": report.sensitivity.analytical_dv01,
            "duration_estimate": report.sensitivity.duration_estimate,
            "scenarios": [
                {
                    "shock_bp": s.shock_bp,
                    "shocked_yield": s.shocked_yield,
                    "dirty_price": s.dirty_price,
                    "clean_price": s.clean_price,
                    "price_change": s.price_change,
                    "pct_change": s.pct_change,
                }
                for s in report.sensitivity.scenarios
            ],
        },
    }
