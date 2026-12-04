# Yubi Bond Pricing Engine — Submission

**Submission Header:** Problem 1 — High-Precision Bond Pricing Engine

**Candidate Name:** PRABHU B

**Degree:** B.E. Computer Science and Engineering

**Institution:** Madras Institute of Technology, Anna University

**Roll Number:** 2023503545

**GitHub Repository Link:** https://github.com/Prabhu-B-26/yubi-bond-pricing-engine

**Target Commit Hash:** `a38e8d3`

## 1. Problem Definition

Build a deterministic, high-precision bond pricing engine that accepts bond specifications and market data (flat yield or zero curve). It calculates coupon schedules, clean and dirty prices, accrued interest, YTM, duration, convexity, DV01, scenario analysis, and demand elasticity. The engine must support unseen inputs, follow financial conventions, and operate without databases or external services.

## 2. Solution Approach with Use Case

The user enters bond details and market data. The engine validates inputs, generates coupon schedules, calculates cash flows, and applies discount factors to determine prices. It then computes YTM and risk measures. Users can also inspect cash flows, analyze yield scenarios and demand elasticity, and process multiple bonds through CSV/JSON input.

A stateless in-memory design avoids database dependencies. Periodic street-convention discounting is used for flat yields, while zero curves use continuous compounding. Brent's method provides robust YTM solving. QuantLib is used for independent reference testing.

## 3. User Interface Design

A React, TypeScript, Vite, and Recharts dashboard provides seven pages:

- **Overview:** Engine summary.
- **Bond Pricing:** Bond inputs and clean/dirty prices.
- **Cash-Flow Analysis:** Coupon and principal schedules.
- **Market Data:** Yield curves and discount factors.
- **Risk Analytics:** Duration, convexity, DV01, and yield scenarios.
- **Demand Analytics:** Price–quantity analysis and elasticity.
- **Batch Processing:** CSV/JSON pricing and result export.

Results are retrieved through live API responses.

## 4. System Architecture & Technical Approach

The architecture follows:

**React Dashboard → FastAPI → Service Layer → Python Pricing Core**

The core contains domain models, conventions, schedules, market data, pricing, analytics, and data-loading modules. Pydantic validates API inputs. Docker Compose runs the backend and frontend.

For cash flows \(CF_i\), dirty price is:

\[
P_{\text{dirty}}=\sum_{i=1}^{N}CF_iDF_i
\]

For flat yield \(y\), compounded \(f\) times annually:

\[
DF_i=\left(1+\frac{y}{f}\right)^{-n_i}
\]

For continuously compounded zero rate \(r(t_i)\):

\[
DF_i=e^{-r(t_i)t_i}
\]

Clean price:

\[
P_{\text{clean}}=P_{\text{dirty}}-AI
\]

YTM is solved using:

\[
P_{\text{dirty}}=\sum_{i=1}^{N}CF_i\left(1+\frac{y}{f}\right)^{-n_i}
\]

Macaulay duration and modified duration are:

\[
D_{\text{Mac}}=\frac{\sum_i t_iCF_iDF_i}{P_{\text{dirty}}}
\qquad
D_{\text{Mod}}=\frac{D_{\text{Mac}}}{1+y/f}
\]

Periodic-compounding convexity:

\[
C=\frac{1}{P_{\text{dirty}}}
\sum_i\frac{CF_i n_i(n_i+1)}
{f^2(1+y/f)^{n_i+2}}
\]

DV01:

\[
DV01=P(y)-P(y+0.0001)
\]

Python, NumPy, and SciPy support numerical calculations; FastAPI and Pydantic provide API validation; Pytest and Hypothesis support testing. Isolated, stateless calculations allow independent requests to be processed concurrently.

## 5. Invariants, Concurrency & Edge Conditions

Automated tests cover 13 pricing invariants, including finite prices, single principal repayment, unique cash-flow dates, monotonic price–yield behaviour, clean/dirty reconciliation, YTM round-trip error below \(10^{-6}\), batch/single equivalence, duration and DV01 consistency, and day-count correctness.

Tested edge cases include invalid face values and coupons, inverted dates, settlement after maturity, unsupported bond types, NaN/inf yields, invalid curves, duplicate tenors, and extremely short bonds. Batch processing handles individual failures without stopping valid rows.

## 6. Empirical Benchmarks & Performance Metrics

Benchmarks were measured using `scripts/run_benchmarks.py` on Windows 11 with Python 3.13 and synthetic inputs.

| Operation | Performance |
|---|---:|
| Single pricing (p50) | ~0.36 ms |
| YTM solving (p50) | ~2.2 ms |
| Risk analytics (p50) | ~4.3 ms |
| Batch of 100 bonds | ~45 ms |
| Approximate throughput | ~2,100 bonds/sec |

Detailed results are in `docs/benchmark_report.md`. QuantLib comparisons showed an exact match for the tested 30/360 US case, differences up to 0.01 for ACT/ACT ISDA, and up to 0.25 for ACT/360 quarterly. These comparisons reflect the tested conventions and discounting methodologies.

## 7. Trade-Off Analysis & Scalability Limits

The engine prioritizes deterministic calculations over persistent storage. Periodic discounting may differ from year-fraction discounting used by reference libraries. At 10× workload, schedule generation, YTM solving, and risk calculations are expected CPU bottlenecks. Proposed improvements include vectorized calculations, optimized batch processing, bounded parallelism, and reusable curve-data caching. Holiday calendars are approximations; floating-rate, callable, and puttable bonds are unsupported.

## 8. AI Assistance Audit Log

**AI tools used:** Devin AI coding agent and ChatGPT for implementation assistance, debugging, and documentation.

**Bug 1:** Coupon-period lookup initially used `prev <= settlement <= next`, assigning coupon-date settlements to the ending period and producing incorrect accrued interest (~2.49 instead of zero). Tests `test_par_bond_at_par_yield` and `test_settlement_on_coupon_date_zero_accrued` exposed the issue. Changing the condition to `prev <= settlement < next` fixed the affected tests.

**Bug 2:** Analytical convexity initially disagreed with numerical convexity by approximately 9% because the periodic discount-factor derivative used an incorrect time exponent. The formula was corrected to the exact second derivative and checked using `test_convexity_analytical_vs_numerical`.