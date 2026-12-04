"""Independent reference-validation helpers (QuantLib optional)."""

from __future__ import annotations

import importlib.util
from datetime import date


def quantlib_available() -> bool:
    return importlib.util.find_spec("QuantLib") is not None


def _ql_date(d: date):
    import QuantLib as ql  # type: ignore
    return ql.Date(d.day, d.month, d.year)


def quantlib_reference_price(
    *,
    issue: date,
    settlement: date,
    maturity: date,
    coupon_rate: float,
    frequency: int,
    day_count: str,
    face_value: float = 100.0,
    yield_: float | None = None,
):
    """Price a fixed-coupon bond with QuantLib for cross-validation.

    Returns None if QuantLib is not installed or the convention is
    unsupported. Used only by reference tests/scripts - never by the core
    engine.
    """
    if not quantlib_available():
        return None
    import QuantLib as ql  # type: ignore

    dc_map = {
        "ACT/ACT ISDA": ql.ActualActual(ql.ActualActual.ISDA),
        "ACT/ACT ICMA": ql.ActualActual(ql.ActualActual.ISMA),
        "ACT/360": ql.Actual360(),
        "ACT/365 Fixed": ql.Actual365Fixed(),
        "30/360 US": ql.Thirty360(ql.Thirty360.USA),
        "30E/360 European": ql.Thirty360(ql.Thirty360.European),
    }
    freq_map = {1: ql.Annual, 2: ql.Semiannual, 4: ql.Quarterly, 12: ql.Monthly}
    dc = dc_map.get(day_count)
    if dc is None or frequency not in freq_map:
        return None
    months = 12 // frequency
    schedule = ql.Schedule(
        _ql_date(issue),
        _ql_date(maturity),
        ql.Period(months, ql.Months),
        ql.NullCalendar(),
        ql.Unadjusted,
        ql.Unadjusted,
        ql.DateGeneration.Backward,
        False,
    )
    bond = ql.FixedRateBond(
        0, face_value, schedule, [coupon_rate], dc,
        ql.Following, face_value,
    )
    engine = ql.DiscountingBondEngine(
        ql.YieldTermStructureHandle(
            ql.FlatForward(
                _ql_date(settlement),
                yield_ or 0.0,
                dc,
                freq_map[frequency],
                ql.Compounded,
            )
        )
    )
    bond.setPricingEngine(engine)
    ql_settle = _ql_date(settlement)
    scale = 100.0 / face_value
    try:
        ref_yield = bond.bondYield(
            float(bond.cleanPrice(yield_ or 0.0, dc, ql.Compounded, freq_map[frequency], ql_settle)),
            dc, ql.Compounded, freq_map[frequency],
        )
    except Exception:
        ref_yield = None
    return {
        "clean_price": bond.cleanPrice(
            yield_ or 0.0, dc, ql.Compounded, freq_map[frequency], ql_settle
        ) * scale,
        "dirty_price": bond.dirtyPrice(
            yield_ or 0.0, dc, ql.Compounded, freq_map[frequency], ql_settle
        ) * scale,
        "accrued": bond.accruedAmount(ql_settle) * scale,
        "yield": ref_yield,
    }
