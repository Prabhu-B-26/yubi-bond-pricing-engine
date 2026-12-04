"""QuantLib reference-validation tests (skipped if QuantLib unavailable)."""

from __future__ import annotations

from datetime import date

import pytest

from bond_engine.services.pricing_service import price_single
from bond_engine.validation.reference_validation import quantlib_available, quantlib_reference_price
from tests.conftest import make_bond

pytestmark = pytest.mark.reference


def test_quantlib_available_or_skip():
    if not quantlib_available():
        pytest.skip("QuantLib not installed")


def test_price_matches_quantlib_fixed_coupon():
    if not quantlib_available():
        pytest.skip("QuantLib not installed")
    b = make_bond(
        issue_date=date(2020, 1, 15),
        settlement_date=date(2024, 7, 15),
        maturity_date=date(2030, 1, 15),
        coupon_rate=0.05,
        coupon_frequency=__import__('bond_engine.domain.enums', fromlist=['CouponFrequency']).CouponFrequency.SEMIANNUAL,
        day_count=__import__('bond_engine.domain.enums', fromlist=['DayCountConvention']).DayCountConvention.ACT_ACT_ISDA,
    )
    ours = price_single(b, annual_yield=0.04).price
    ref = quantlib_reference_price(
        issue=b.issue_date,
        settlement=b.settlement_date,
        maturity=b.maturity_date,
        coupon_rate=b.coupon_rate,
        frequency=2,
        day_count="ACT/ACT ISDA",
        face_value=100.0,
        yield_=0.04,
    )
    if ref is None:
        pytest.skip("QuantLib could not price this instrument")
    # QuantLib prices per 100 face already; our basis is percent of par.
    assert ours.clean_price == pytest.approx(ref["clean_price"], abs=0.05)
    assert ours.dirty_price == pytest.approx(ref["dirty_price"], abs=0.05)
