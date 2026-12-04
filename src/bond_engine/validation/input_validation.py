"""Input validation for bonds and market data."""

from __future__ import annotations

import math
from datetime import date

from bond_engine.domain.enums import BondType, CouponFrequency, DayCountConvention
from bond_engine.domain.exceptions import UnsupportedFeatureError, ValidationError
from bond_engine.domain.models import Bond

SUPPORTED_BOND_TYPES = {BondType.FIXED_RATE, BondType.ZERO_COUPON}
SUPPORTED_DAY_COUNTS = set(DayCountConvention)
SUPPORTED_FREQUENCIES = {1, 2, 4, 12}


def validate_bond(bond: Bond) -> None:
    """Validate a Bond domain object. Raises ValidationError on problems."""
    if not bond.bond_id or not isinstance(bond.bond_id, str):
        raise ValidationError("bond_id is required and must be a string")

    if bond.bond_type not in SUPPORTED_BOND_TYPES:
        raise UnsupportedFeatureError(
            f"bond type '{bond.bond_type.value}' is not supported; "
            "only FixedRate and ZeroCoupon bonds are implemented"
        )

    if not math.isfinite(bond.face_value) or bond.face_value <= 0:
        raise ValidationError("face_value must be a positive finite number")
    if bond.face_value > 1e12:
        raise ValidationError("face_value exceeds supported maximum (1e12)")

    if not math.isfinite(bond.coupon_rate):
        raise ValidationError("coupon_rate must be finite")
    if bond.coupon_rate < 0:
        raise ValidationError("coupon_rate must be non-negative")
    if bond.coupon_rate > 1.0:
        raise ValidationError("coupon_rate above 100% is not supported")

    if bond.bond_type == BondType.ZERO_COUPON:
        # coupon rate must be zero for zero-coupon bonds
        if bond.coupon_rate != 0.0:
            raise ValidationError("zero-coupon bonds must have coupon_rate = 0")
    elif bond.coupon_rate == 0.0:
        # a fixed-rate bond with 0% coupon behaves like a zero; allowed
        pass

    if not isinstance(bond.issue_date, date):
        raise ValidationError("issue_date must be a valid date")
    maturity = bond.effective_maturity()
    if not isinstance(maturity, date):
        raise ValidationError("maturity_date must be a valid date")
    if maturity <= bond.issue_date:
        raise ValidationError("maturity_date must be after issue_date")

    settle = bond.effective_settlement()
    if not isinstance(settle, date):
        raise ValidationError("settlement_date must be a valid date")
    if settle > maturity:
        raise ValidationError("settlement_date must not be after maturity_date")

    freq = bond.coupon_frequency
    try:
        freq_val = CouponFrequency(freq).value if not isinstance(freq, CouponFrequency) else freq.value
    except ValueError:
        raise ValidationError(f"invalid coupon_frequency: {freq}")
    if freq_val not in SUPPORTED_FREQUENCIES:
        raise ValidationError(f"coupon_frequency must be one of {sorted(SUPPORTED_FREQUENCIES)}")

    if bond.day_count not in SUPPORTED_DAY_COUNTS:
        raise ValidationError(f"unsupported day-count convention: {bond.day_count}")

    if bond.first_coupon_date is not None:
        if not isinstance(bond.first_coupon_date, date):
            raise ValidationError("first_coupon_date must be a valid date")
        if bond.first_coupon_date <= bond.issue_date:
            raise ValidationError("first_coupon_date must be after issue_date")
        if bond.first_coupon_date >= maturity:
            raise ValidationError("first_coupon_date must be before maturity_date")

    if bond.last_coupon_date is not None:
        if not isinstance(bond.last_coupon_date, date):
            raise ValidationError("last_coupon_date must be a valid date")
        if bond.last_coupon_date > maturity:
            raise ValidationError("last_coupon_date must not be after maturity_date")

    if bond.currency is not None and (not isinstance(bond.currency, str) or len(bond.currency) != 3):
        raise ValidationError("currency must be a 3-letter ISO code")


def validate_yield(y: float, context: str = "yield") -> float:
    if not math.isfinite(y):
        raise ValidationError(f"{context} must be finite")
    if y <= -1.0:
        raise ValidationError(f"{context} must be greater than -100%")
    if y > 10.0:
        raise ValidationError(f"{context} above 1000% is not supported")
    return float(y)
