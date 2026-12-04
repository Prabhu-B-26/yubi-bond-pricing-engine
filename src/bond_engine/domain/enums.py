"""Enumerations for the bond pricing domain."""

from __future__ import annotations

import enum


class DayCountConvention(str, enum.Enum):
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"
    ACT_360 = "ACT/360"
    ACT_365_FIXED = "ACT/365 Fixed"
    THIRTY_360_US = "30/360 US"
    THIRTY_E_360_EUROPEAN = "30E/360 European"


class BusinessDayConvention(str, enum.Enum):
    FOLLOWING = "Following"
    MODIFIED_FOLLOWING = "Modified Following"
    PRECEDING = "Preceding"
    MODIFIED_PRECEDING = "Modified Preceding"
    UNADJUSTED = "Unadjusted"


class CalendarName(str, enum.Enum):
    NONE = "None"
    WEEKENDS_ONLY = "WeekendsOnly"
    US_SETTLEMENT = "USSettlement"
    TARGET = "TARGET"


class CouponFrequency(int, enum.Enum):
    ANNUAL = 1
    SEMIANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12

    @property
    def months_per_period(self) -> int:
        return 12 // self.value

    @property
    def periods_per_year(self) -> int:
        return self.value


class BondType(str, enum.Enum):
    FIXED_RATE = "FixedRate"
    ZERO_COUPON = "ZeroCoupon"
    FLOATING_RATE = "FloatingRate"
    CALLABLE = "Callable"
    PUTTABLE = "Puttable"


class CompoundingConvention(str, enum.Enum):
    SIMPLE = "Simple"
    COMPOUNDED_ANNUALLY = "Annual"
    COMPOUNDED_SEMIANNUALLY = "Semiannual"
    COMPOUNDED_QUARTERLY = "Quarterly"
    CONTINUOUS = "Continuous"
