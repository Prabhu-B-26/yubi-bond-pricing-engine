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


# Accepted aliases for day-count conventions. Keys are normalized
# (upper-cased, whitespace collapsed). Used by both the REST API and the
# CSV/JSON loaders so every entry point accepts the same spellings.
DAY_COUNT_ALIASES: dict[str, DayCountConvention] = {
    "ACT/ACT ISDA": DayCountConvention.ACT_ACT_ISDA,
    "ACT/ACT": DayCountConvention.ACT_ACT_ISDA,
    "ISDA": DayCountConvention.ACT_ACT_ISDA,
    "ACT/ACT ICMA": DayCountConvention.ACT_ACT_ICMA,
    "ACT/ACT-ICMA": DayCountConvention.ACT_ACT_ICMA,
    "ICMA": DayCountConvention.ACT_ACT_ICMA,
    "ACT/360": DayCountConvention.ACT_360,
    "ACT/365 FIXED": DayCountConvention.ACT_365_FIXED,
    "ACT/365F": DayCountConvention.ACT_365_FIXED,
    "ACT/365": DayCountConvention.ACT_365_FIXED,
    "30/360 US": DayCountConvention.THIRTY_360_US,
    "30/360": DayCountConvention.THIRTY_360_US,
    "30/360 BOND BASIS": DayCountConvention.THIRTY_360_US,
    "BOND BASIS": DayCountConvention.THIRTY_360_US,
    "30E/360 EUROPEAN": DayCountConvention.THIRTY_E_360_EUROPEAN,
    "30E/360": DayCountConvention.THIRTY_E_360_EUROPEAN,
    "30E/360 EUROBOND": DayCountConvention.THIRTY_E_360_EUROPEAN,
    "EUROBOND BASIS": DayCountConvention.THIRTY_E_360_EUROPEAN,
}


def _normalize_key(s: str) -> str:
    return " ".join(str(s).strip().upper().split())


def parse_day_count(value) -> DayCountConvention:
    """Parse a day-count convention string, accepting documented aliases.

    Raises ValueError for unsupported values.
    """
    if isinstance(value, DayCountConvention):
        return value
    key = _normalize_key(value)
    if key in DAY_COUNT_ALIASES:
        return DAY_COUNT_ALIASES[key]
    # also accept exact enum values not in the alias table
    for member in DayCountConvention:
        if _normalize_key(member.value) == key:
            return member
    raise ValueError(
        f"unsupported day-count convention: {value!r}. "
        f"Accepted: {sorted(DAY_COUNT_ALIASES)}"
    )
