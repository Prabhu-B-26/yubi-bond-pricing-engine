"""Accrued-interest helpers (re-export of schedule logic for API clarity)."""

from __future__ import annotations

from datetime import date

from bond_engine.domain.models import Bond
from bond_engine.schedules.cashflows import accrued_interest as _accrued
from bond_engine.schedules.generator import CouponSchedule


def accrued_interest(bond: Bond, schedule: CouponSchedule, settlement: date) -> float:
    """Accrued interest in currency units on `bond.face_value`."""
    return _accrued(bond, schedule, settlement)
