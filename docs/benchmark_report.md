# Benchmark report

Environment: Windows 11, Python 3.13.1, AMD64. Measured by
`scripts/run_benchmarks.py` (results in `benchmark_results.json`).

| Benchmark | n | mean (ms) | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|---|---|
| Single-bond pricing | 500 | 0.467 | 0.360 | 1.050 | 1.470 |
| YTM solver (Brent) | 100 | 2.894 | 2.156 | 5.718 | 6.997 |
| Risk analytics (duration+convexity+DV01+scenarios) | 100 | 4.656 | 4.255 | 6.630 | 7.229 |
| Batch pricing, 50 bonds | 50 | 22.24 | 21.06 | 33.34 | 36.03 |
| Batch pricing, 100 bonds | 50 | 46.98 | 44.90 | 65.62 | 70.89 |

Batch throughput ≈ 2,100 bonds/second at this bond complexity
(~10–20 cash flows each). Scaling is linear in bond count.

## QuantLib reference comparison

`scripts/validate_reference.py`, QuantLib 1.44, prices per 100 face:

| Case | Convention | Ours clean | QL clean | Diff |
|---|---|---|---|---|
| REF-1 semiannual | ACT/ACT ISDA | 104.905637 | 104.895548 | 0.010089 |
| REF-2 annual | 30/360 US | 88.846744 | 88.846744 | 0.000000 |
| REF-3 quarterly | ACT/360 | 109.111659 | 108.869206 | 0.242453 |

Interpretation: REF-2 matches exactly. REF-1/REF-3 differ because our
constant-yield discounting counts **coupon periods** (street convention)
while QuantLib discounts by **day-count year fractions**. Both are valid
conventions; the difference is a documented methodology choice, not an
error. REF-3's larger gap reflects quarterly compounding sensitivity to
the intra-period fraction.
