"""Holiday calendars and business-day logic."""

from __future__ import annotations

from datetime import date, timedelta

from bond_engine.domain.enums import BusinessDayConvention, CalendarName
from bond_engine.domain.exceptions import ValidationError


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """Return the n-th `weekday` (Mon=0) of month."""
    d = date(year, month, 1)
    offset = (weekday - d.weekday()) % 7
    return d + timedelta(days=offset + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    if month == 12:
        d = date(year, 12, 31)
    else:
        d = date(year, month + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _easter_sunday(year: int) -> date:
    """Anonymous Gregorian algorithm."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _us_federal_holidays(year: int) -> set[date]:
    """Approximate US federal holidays (SIFMA-style for settlement calcs)."""
    hols = {
        date(year, 1, 1),                                   # New Year's Day
        _nth_weekday(year, 1, 0, 3),                        # MLK Jr. Day
        _nth_weekday(year, 2, 0, 3),                        # Washington's Birthday
        _last_weekday(year, 5, 0),                          # Memorial Day
        date(year, 6, 19),                                  # Juneteenth
        date(year, 7, 4),                                   # Independence Day
        _nth_weekday(year, 9, 0, 1),                        # Labor Day
        _nth_weekday(year, 10, 0, 2),                       # Columbus Day
        date(year, 11, 11),                                 # Veterans Day
        _nth_weekday(year, 11, 3, 4),                       # Thanksgiving
        date(year, 12, 25),                                 # Christmas
    }
    # observed shifts for fixed-date holidays falling on weekends
    out = set()
    for h in hols:
        if h.weekday() == 5:
            out.add(h - timedelta(days=1))
        elif h.weekday() == 6:
            out.add(h + timedelta(days=1))
        else:
            out.add(h)
    return out


def _target_holidays(year: int) -> set[date]:
    """TARGET (Trans-European) holiday set, TARGET closing days."""
    hols = {
        date(year, 1, 1),
        _easter_sunday(year) - timedelta(days=2),           # Good Friday
        date(year, 4, 27),
        date(year, 5, 1),
        _easter_sunday(year) + timedelta(days=1),           # Easter Monday
        date(year, 12, 25),
        date(year, 12, 26),
    }
    out = set()
    for h in hols:
        if h.weekday() == 5:
            out.add(h + timedelta(days=2))   # TARGET: Sat holiday -> Monday
        elif h.weekday() == 6:
            out.add(h + timedelta(days=1))
        else:
            out.add(h)
    # New Year observed
    ny = date(year, 1, 1)
    if ny.weekday() == 5:
        out.discard(ny); out.add(date(year - 1, 12, 30))
    if ny.weekday() == 6:
        out.discard(ny); out.add(date(year - 1, 12, 31))
    out.add(ny)
    return out


class Calendar:
    """Business-day calendar."""

    def __init__(self, name: CalendarName = CalendarName.WEEKENDS_ONLY):
        self.name = name

    def holidays(self, year: int) -> set[date]:
        if self.name == CalendarName.US_SETTLEMENT:
            return _us_federal_holidays(year)
        if self.name == CalendarName.TARGET:
            return _target_holidays(year)
        return set()

    def is_business_day(self, d: date) -> bool:
        if d.weekday() >= 5:  # Sat/Sun
            return False
        return d not in self.holidays(d.year)

    def adjust(self, d: date, convention: BusinessDayConvention) -> date:
        """Adjust a date to a business day per convention."""
        if convention == BusinessDayConvention.UNADJUSTED:
            return d
        if self.is_business_day(d):
            return d

        def forward(x: date) -> date:
            while not self.is_business_day(x):
                x += timedelta(days=1)
            return x

        def backward(x: date) -> date:
            while not self.is_business_day(x):
                x -= timedelta(days=1)
            return x

        if convention == BusinessDayConvention.FOLLOWING:
            return forward(d)
        if convention == BusinessDayConvention.PRECEDING:
            return backward(d)
        if convention == BusinessDayConvention.MODIFIED_FOLLOWING:
            fwd = forward(d)
            # roll back to same month if forward crossed a month boundary
            if fwd.month != d.month:
                return backward(d)
            return fwd
        if convention == BusinessDayConvention.MODIFIED_PRECEDING:
            back = backward(d)
            if back.month != d.month:
                return forward(d)
            return back
        raise ValidationError(f"unsupported business-day convention: {convention}")

    def adjust_schedule(self, dates: list[date], convention: BusinessDayConvention) -> list[date]:
        return [self.adjust(d, convention) for d in dates]


def make_calendar(name: CalendarName | str) -> Calendar:
    if isinstance(name, str):
        name = CalendarName(name)
    return Calendar(name)
