# Testing

## Layout

| Suite | Contents |
|---|---|
| `tests/unit/` | Day counts, schedules, pricer, analytics, YTM |
| `tests/integration/` | FastAPI endpoints via TestClient (real HTTP semantics) |
| `tests/edge_cases/` | Invalid inputs, extreme values, impossible YTM targets |
| `tests/invariants/` | The 13 required financial invariants |
| `tests/property/` | Hypothesis property tests (price positivity, monotonicity, clean+accrued=dirty) |
| `tests/reference/` | QuantLib cross-validation (auto-skipped if QuantLib missing) |
| `tests/performance/` | Latency smoke bounds |

## Running

```bash
pip install -e . pytest pytest-benchmark hypothesis QuantLib httpx python-multipart
python -m pytest tests -q
```

Latest run: **109 passed, 0 failed** (Python 3.13, Windows 11).

## The 13 invariants

1. Valid prices are finite — `test_invariant_finite_prices`
2. Zero-coupon bonds generate no coupon payments — `test_invariant_zero_coupon_no_coupons`
3. Principal repaid exactly once — `test_invariant_principal_once`
4. Price decreases as yield increases — `test_invariant_price_decreases_with_yield`
5. clean + accrued = dirty — `test_invariant_clean_plus_accrued`
6. Schedules correctly ordered — `test_invariant_schedule_ordered`
7. No duplicate dates — `test_invariant_no_duplicate_dates`
8. Deterministic calculations — `test_invariant_deterministic`
9. YTM reproduces target price — `test_invariant_ytm_roundtrip`
10. Batch == individual pricing — `test_invariant_batch_equals_single`
11. No NaN/inf outputs — `test_invariant_no_nan_inf`
12. Duration/DV01 agree with repricing — `test_invariant_duration_dv01_consistency`
13. Day-count fractions respect convention — `test_invariant_daycount_convention_respected`

## QuantLib reference

`tests/reference/test_quantlib_reference.py` compares clean/dirty price
against QuantLib's `FixedRateBond` for a semiannual ACT/ACT ISDA bond
(tolerance 0.05 per 100). `scripts/validate_reference.py` prints a
three-case comparison table. The engine never calls QuantLib at runtime.

## Performance tests

`tests/performance/test_performance.py` asserts generous latency bounds;
real measurements live in `scripts/run_benchmarks.py` →
`benchmark_results.json` (see `docs/benchmark_report.md`).
