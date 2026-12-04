"""Performance smoke tests (benchmark marker)."""

from __future__ import annotations

import time

import pytest

from bond_engine.services.pricing_service import price_batch, price_single, risk_metrics, yield_to_maturity
from tests.conftest import make_bond

pytestmark = pytest.mark.benchmark


def _bench(fn, *args, **kwargs):
    t0 = time.perf_counter()
    fn(*args, **kwargs)
    return (time.perf_counter() - t0) * 1000.0


def test_single_pricing_latency():
    b = make_bond()
    ms = _bench(price_single, b, annual_yield=0.05)
    assert ms < 500  # generous bound; actual ~ms


def test_ytm_solver_latency():
    b = make_bond()
    target = price_single(b, annual_yield=0.05).price.clean_price
    ms = _bench(yield_to_maturity, b, clean_price=target)
    assert ms < 2000


def test_batch_pricing_scales():
    bonds = [make_bond(bond_id=f"B{i}") for i in range(50)]
    t0 = time.perf_counter()
    price_batch(bonds, annual_yield=0.05)
    elapsed = time.perf_counter() - t0
    assert elapsed < 10.0


def test_risk_analytics_latency():
    b = make_bond()
    ms = _bench(risk_metrics, b, 0.05)
    assert ms < 2000
