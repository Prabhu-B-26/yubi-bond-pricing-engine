# Submission — Yubi Bond Pricing Engine

## 1. Problem Definition

Build a deterministic, high-precision bond pricing engine accepting arbitrary
bond specifications and market data (flat yield or zero curve), computing
schedules, clean/dirty prices, accrued interest, YTM, duration, convexity,
DV01, scenario analysis, and demand elasticity — generalizing to unseen
inputs, with no database or external services.

## 2. Solution Approach / Use Case

A layered Python engine (`src/bond_engine`) implements six day-count
conventions, backward coupon-schedule generation with irregular first/last
coupons, street-convention periodic-compounding discounting, Brent-solved
YTM, and closed-form risk analytics. A FastAPI backend exposes it; a React
dashboard consumes it. QuantLib is used only for independent reference
tests.

## 3. UI

React + TypeScript + Vite + Recharts dashboard with seven pages: Overview,
Bond Pricing (form → clean/dirty/accrued), Cash-Flow Analysis (full table),
Market Data (yield-curve and discount-factor charts), Risk Analytics
(duration/convexity/DV01 + shock scenario chart), Demand Analytics
(price–quantity scatter + elasticity estimates with assumptions), and Batch
Processing (CSV/JSON upload + batch pricing + export). All values come from
live API responses.

## 4. Architecture / Technical Approach

FastAPI routes → services → pure-Python core (domain, conventions,
schedules, market_data, pricing, analytics, data_loader). Pydantic schemas,
consistent 422 error mapping, in-memory computation only. Docker + Compose
serves API (python:3.11-slim) and frontend (node build → nginx).

## 5. Invariants / Edge Cases

13 automated invariants: finite prices, single principal repayment, no
duplicate dates, monotonic price–yield, clean+accrued=dirty, YTM round-trip
(<1e-6), batch≡single, duration/DV01 vs repricing, day-count correctness.
Edge cases: negative/zero face, bad coupons, inverted dates, settlement
after maturity, unsupported bond types (rejected, not mispriced), NaN/inf
yields, invalid curves (duplicates, unsorted, NaN), extreme short bonds.

## 6. Empirical Benchmarks

Measured (`scripts/run_benchmarks.py`, Python 3.13, Win11): single pricing
p50 ≈ 0.36 ms; YTM p50 ≈ 2.2 ms; risk analytics p50 ≈ 4.3 ms; batch of 100
bonds ≈ 45 ms (~2,100 bonds/s). Full table in `docs/benchmark_report.md`.
QuantLib reference: exact match on 30/360 US; ≤0.01 diff ACT/ACT ISDA;
≤0.25 diff ACT/360 quarterly (documented discounting-methodology
difference).

## 7. Tradeoffs / Scalability

Coupon-period discounting (street) vs QuantLib year-fraction discounting —
chose street convention, documented. Stateless in-memory design means no
persistence (per constraints) and horizontal scalability; batch is linear.
Holiday calendars are approximations. Python float64 suffices at price
scales ~1e2 with 1e-10 solver tolerance.

## 8. AI Audit Log

**Genuine mistake:** the enclosing-coupon-period lookup used
`prev <= settlement <= next`, so a settlement exactly on a coupon date was
assigned to the *ending* period — producing a full coupon of accrued
interest (~2.49 instead of 0) and clean≠dirty−accrued errors. Detected by
`test_par_bond_at_par_yield` and `test_settlement_on_coupon_date_zero_accrued`
failing (clean price 95.02 vs expected ~100). Fixed by switching to
`prev <= settlement < next` in the pricer, accrued-interest, and
`current_period` helpers; both tests then passed and the QuantLib accrued
comparison improved. A second real bug — analytical convexity initially
used `Σt²·PV/(P(1+y/f)²)` with time in years, disagreeing with numerical
convexity by ~9% — was caught by `test_convexity_analytical_vs_numerical`
and corrected to the exact second derivative of the periodic discount
factor.
