"""Core domain models for the bond pricing engine.

Price convention: all prices are expressed per 100 units of face value
(a percentage of par). Cash flows are computed on the actual face value and
then scaled to the per-100 basis by the pricer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Optional

from bond_engine.domain.enums import (
    BondType,
    BusinessDayConvention,
    CalendarName,
    CouponFrequency,
    DayCountConvention,
)


@dataclass(frozen=True)
class Bond:
    """Bond instrument specification.

    Only fixed-rate coupon bonds and zero-coupon bonds are supported.
    Floating-rate, callable, and puttable bonds are rejected by validation.
    """

    bond_id: str
    face_value: float = 100.0
    coupon_rate: float = 0.0  # annual rate as a decimal, e.g. 0.05 = 5%
    issue_date: date = field(default_factory=date.today)
    settlement_date: Optional[date] = None
    maturity_date: Optional[date] = None
    coupon_frequency: CouponFrequency = CouponFrequency.SEMIANNUAL
    day_count: DayCountConvention = DayCountConvention.ACT_ACT_ISDA
    business_day_convention: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING
    calendar: CalendarName = CalendarName.WEEKENDS_ONLY
    first_coupon_date: Optional[date] = None
    last_coupon_date: Optional[date] = None
    currency: str = "USD"
    bond_type: BondType = BondType.FIXED_RATE
    price_basis: str = "percent_of_par"  # informational; engine outputs per 100 face

    def effective_settlement(self) -> date:
        return self.settlement_date or self.issue_date

    def effective_maturity(self) -> date:
        if self.maturity_date is None:
            raise ValueError("maturity_date is required")
        return self.maturity_date

    def is_zero_coupon(self) -> bool:
        return self.bond_type == BondType.ZERO_COUPON or self.coupon_rate == 0.0
