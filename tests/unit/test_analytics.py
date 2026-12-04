"""Tests for YTM solver, duration, convexity, DV01, scenarios, elasticity."""

from __future__ import annotations

import math

import pytest

from bond_engine.analytics.convexity import analytical_convexity, numerical_convexity
from bond_engine.analytics.duration import duration_metrics
from bond_engine.analytics.dv01 import dv01, dv01_central
from bond_engine.analytics.elasticity import (
    DemandObservation,
    arc_elasticity,
    estimate_elasticity,
    point_elasticity,
    regression_elasticity,
)
from bond_engine.domain.exceptions import ConvergenceError, ValidationError
from bond_engine.pricing.bond_pricer import price_bond
from bond_engine.pricing.yield_solver import solve_ytm
from bond_engine.services.pricing_service import price_single, yield_to_maturity
from tests.conftest import make_bond


def test_ytm_reproduces_price(discount_bond):
    target = price_single(discount_bond, annual_yield=0.06).price.clean_price
    res = yield_to_maturity(discount_bond, clean_price=target)
    assert res.yield_to_maturity == pytest.approx(0.06, abs=1e-8)
    assert res.price_error < 1e-6


def test_ytm_zero_coupon(zero_bond):
    target = price_single(zero_bond, annual_yield=0.05).price.dirty_price
    res = yield_to_maturity(zero_bond, dirty_price=target)
    assert res.yield_to_maturity == pytest.approx(0.05, abs=1e-6)


def test_ytm_premium_and_discount():
    for coupon, y in [(0.08, 0.04), (0.02, 0.07)]:
        b = make_bond(coupon_rate=coupon)
        target = price_single(b, annual_yield=y).price.clean_price
        res = yield_to_maturity(b, clean_price=target)
        assert res.yield_to_maturity == pytest.approx(y, abs=1e-7)


def test_ytm_invalid_price():
    b = make_bond()
    with pytest.raises(ValidationError):
        yield_to_maturity(b)  # no price
    with pytest.raises(ValidationError):
        yield_to_maturity(b, clean_price=-5)


def test_duration_positive(discount_bond):
    res = price_single(discount_bond, annual_yield=0.05)
    dur = duration_metrics(discount_bond, res.price)
    assert dur.macaulay_duration > 0
    assert dur.modified_duration < dur.macaulay_duration or dur.macaulay_duration == 0


def test_duration_matches_bond_life(discount_bond):
    res = price_single(discount_bond, annual_yield=0.05)
    dur = duration_metrics(discount_bond, res.price)
    # macaulay duration must be less than time to maturity (~5.5y) and > 0
    assert 0 < dur.macaulay_duration < 6.0


def test_convexity_positive(discount_bond):
    res = price_single(discount_bond, annual_yield=0.05)
    c = analytical_convexity(discount_bond, res.price)
    assert c > 0


def test_convexity_analytical_vs_numerical(discount_bond):
    res = price_single(discount_bond, annual_yield=0.05)
    a = analytical_convexity(discount_bond, res.price)
    n = numerical_convexity(discount_bond, res.price, bump=1e-4)
    assert a == pytest.approx(n, rel=0.05)


def test_dv01_positive_and_matches_duration(discount_bond):
    res = price_single(discount_bond, annual_yield=0.05)
    d = dv01(discount_bond, res.price)
    assert d.dv01 > 0
    # approx: DV01 ~ modified_duration * price * 1e-4
    dur = duration_metrics(discount_bond, res.price)
    approx = dur.modified_duration * res.price.dirty_price * 1e-4
    assert d.dv01 == pytest.approx(approx, rel=0.02)
    dc = dv01_central(discount_bond, res.price)
    assert dc == pytest.approx(d.dv01, rel=0.01)


def test_scenario_prices_monotonic(discount_bond):
    from bond_engine.services.pricing_service import risk_metrics
    rep = risk_metrics(discount_bond, 0.05, shocks_bp=[-100, 0, 100])
    prices = {s.shock_bp: s.dirty_price for s in rep.sensitivity.scenarios}
    assert prices[-100] > prices[0] > prices[100]


def test_elasticity_point():
    obs = [DemandObservation(100, 10), DemandObservation(110, 8)]
    r = point_elasticity(obs)
    assert r.elasticity < 0  # normal demand: price up, quantity down


def test_elasticity_arc():
    obs = [DemandObservation(100, 10), DemandObservation(120, 8), DemandObservation(90, 12)]
    r = arc_elasticity(obs)
    assert math.isfinite(r.elasticity)


def test_elasticity_regression():
    # Q = 1000 * P^-1.5 -> log-log slope = -1.5
    obs = [DemandObservation(p, 1000 * p ** -1.5) for p in (90, 100, 110, 120, 130)]
    r = regression_elasticity(obs)
    assert r.elasticity == pytest.approx(-1.5, abs=0.05)
    assert r.r_squared is not None and r.r_squared > 0.99


def test_elasticity_auto_and_errors():
    obs = [DemandObservation(100, 10), DemandObservation(110, 8)]
    r = estimate_elasticity(obs, method="auto")
    assert r.method == "point"
    with pytest.raises(ValidationError):
        estimate_elasticity([DemandObservation(100, 10)])
    with pytest.raises(ValidationError):
        estimate_elasticity([DemandObservation(-1, 10), DemandObservation(100, 5)])
