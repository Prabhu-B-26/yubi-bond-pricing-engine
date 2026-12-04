"""Business-day helpers (thin wrapper over Calendar for schedule use)."""

from __future__ import annotations

from datetime import date

from bond_engine.conventions.calendars import Calendar


def is_business_day(d: date, calendar: Calendar | None = None) -> bool:
    cal = calendar or Calendar()
    return cal.is_business_day(d)


def adjust_date(
    d: date,
    convention,
    calendar: Calendar | None = None,
) -> date:
    cal = calendar or Calendar()
    return cal.adjust(d, convention)
