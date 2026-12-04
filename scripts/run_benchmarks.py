"""Reproducible performance benchmarks (writes benchmark_results.json)."""

from __future__ import annotations

import json
import platform
import statistics
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bond_engine.domain.enums import BondType, CouponFrequency
from bond_engine.domain.models import Bond
from bond_engine.services.pricing_service import (
    price_batch,
    price_single,
    risk_metrics,
    yield_to_maturity,
)


def make_bond(i: int) -> Bond:
    return Bond(
        bond_id=f"BENCH-{i}",
        face_value=100.0,
        coupon_rate=0.03 + (i % 7) * 0.01,
        issue_date=date(2020, 1, 15),
        settlement_date=date(2024, 7, 15),
        maturity_date=date(2030 + (i % 5), 1, 15),
        coupon_frequency=CouponFrequency.SEMIANNUAL,
    )


def timeit(fn, n=200):
    samples = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    samples.sort()
    return {
        "n": n,
        "mean_ms": statistics.mean(samples),
        "p50_ms": samples[n // 2],
        "p95_ms": samples[int(n * 0.95)],
        "p99_ms": samples[int(n * 0.99)],
        "min_ms": samples[0],
        "max_ms": samples[-1],
    }


def main() -> None:
    bond = make_bond(0)
    bonds = [make_bond(i) for i in range(100)]
    target = price_single(bond, annual_yield=0.05).price.clean_price

    results = {
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "single_pricing": timeit(lambda: price_single(bond, annual_yield=0.05), 500),
        "ytm_solver": timeit(lambda: yield_to_maturity(bond, clean_price=target), 100),
        "risk_analytics": timeit(lambda: risk_metrics(bond, 0.05), 100),
        "batch_50": timeit(lambda: price_batch(bonds[:50], annual_yield=0.05), 50),
        "batch_100": timeit(lambda: price_batch(bonds, annual_yield=0.05), 50),
    }
    out = ROOT / "benchmark_results.json"
    out.write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
