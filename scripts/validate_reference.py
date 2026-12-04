"""Run QuantLib reference comparisons where QuantLib is installed."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bond_engine.domain.enums import CouponFrequency, DayCountConvention
from bond_engine.domain.models import Bond
from bond_engine.services.pricing_service import price_single
from bond_engine.validation.reference_validation import quantlib_available, quantlib_reference_price

CASES = [
    dict(
        bond_id="REF-1",
        coupon_rate=0.05,
        frequency=2,
        day_count="ACT/ACT ISDA",
        issue=date(2020, 1, 15), settlement=date(2024, 7, 15), maturity=date(2030, 1, 15),
        y=0.04,
    ),
    dict(
        bond_id="REF-2",
        coupon_rate=0.03,
        frequency=1,
        day_count="30/360 US",
        issue=date(2019, 6, 1), settlement=date(2024, 3, 1), maturity=date(2029, 6, 1),
        y=0.055,
    ),
    dict(
        bond_id="REF-3",
        coupon_rate=0.07,
        frequency=4,
        day_count="ACT/360",
        issue=date(2021, 9, 15), settlement=date(2024, 11, 15), maturity=date(2028, 9, 15),
        y=0.045,
    ),
]


def main() -> int:
    if not quantlib_available():
        print("QuantLib not installed - reference validation skipped.")
        print("Install with: pip install QuantLib")
        return 0
    print(f"{'case':8} {'ours_clean':>12} {'ql_clean':>12} {'diff':>10} {'ours_dirty':>12} {'ql_dirty':>12} {'diff':>10}")
    max_diff = 0.0
    for c in CASES:
        freq = {1: CouponFrequency.ANNUAL, 2: CouponFrequency.SEMIANNUAL,
                4: CouponFrequency.QUARTERLY, 12: CouponFrequency.MONTHLY}[c["frequency"]]
        dc = DayCountConvention(c["day_count"])
        bond = Bond(
            bond_id=c["bond_id"], coupon_rate=c["coupon_rate"],
            issue_date=c["issue"], settlement_date=c["settlement"], maturity_date=c["maturity"],
            coupon_frequency=freq, day_count=dc,
        )
        ours = price_single(bond, annual_yield=c["y"]).price
        ref = quantlib_reference_price(
            issue=c["issue"], settlement=c["settlement"], maturity=c["maturity"],
            coupon_rate=c["coupon_rate"], frequency=c["frequency"],
            day_count=c["day_count"], face_value=100.0, yield_=c["y"],
        )
        if ref is None:
            print(f"{c['bond_id']:8} QuantLib could not price")
            continue
        d_clean = abs(ours.clean_price - ref["clean_price"])
        d_dirty = abs(ours.dirty_price - ref["dirty_price"])
        max_diff = max(max_diff, d_clean, d_dirty)
        print(f"{c['bond_id']:8} {ours.clean_price:12.6f} {ref['clean_price']:12.6f} {d_clean:10.6f} "
              f"{ours.dirty_price:12.6f} {ref['dirty_price']:12.6f} {d_dirty:10.6f}")
    print(f"\nMax abs diff: {max_diff:.6f} (per 100 face)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
