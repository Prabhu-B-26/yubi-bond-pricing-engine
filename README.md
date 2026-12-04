# Yubi Bond Pricing Engine

A deterministic, high-precision **bond pricing engine** built for the Yubi
Engineering Campus Challenge. It prices fixed-rate and zero-coupon bonds,
generates coupon schedules under multiple market conventions, computes
clean/dirty prices, yield-to-maturity, duration, convexity, DV01, scenario
analysis, and price elasticity of demand — all in memory, with no database
and no external data providers.

## Quick Start

### Prerequisites
- Docker Desktop (Windows/macOS) or Docker Engine (Linux)
- Docker Compose
- Internet connection for the initial build

### Run the Application

1. Clone the repository:

   ```bash
   git clone https://github.com/Prabhu-B-26/yubi-bond-pricing-engine.git
   ```

2. Navigate to the project directory:

   ```bash
   cd yubi-bond-pricing-engine
   ```

3. Build and start the application:

   ```bash
   docker compose up --build
   ```

4. Open the application:

   | Service | URL |
   |---|---|
   | Frontend | http://localhost:5173 |
   | Backend API | http://localhost:8000 |
   | API Documentation | http://localhost:8000/docs |

### Stop the Application

Press `Ctrl + C`, then execute:

```bash
docker compose down
```

### Run Again

After the initial build, start the application using:

```bash
docker compose up
```

Docker Compose builds and runs the frontend and backend services together. No manual Python or Node.js environment setup is required.
## Problem definition

Given a bond specification (coupon, dates, frequency, day-count and
business-day conventions) and market data (a flat yield or a zero curve),
compute the bond's fair price and risk analytics. The engine must
generalize to unseen inputs: nothing is hardcoded to the sample dataset.

## Architecture

```
React/Vite dashboard ──HTTP──> FastAPI (api/routes) ──> services ──> core engine
                                     │                     │
                                     │                     ├─ domain (Bond model, enums)
                                     │                     ├─ conventions (day counts, calendars)
                                     │                     ├─ schedules (coupon dates, cash flows)
                                     │                     ├─ market_data (zero curves, interpolation)
                                     │                     ├─ pricing (dirty/clean price, YTM solver)
                                     │                     ├─ analytics (duration, convexity, DV01,
                                     │                     │             scenarios, elasticity)
                                     │                     └─ data_loader (CSV/JSON, no DB)
                                     └─ pydantic schemas, consistent error responses
```

The core engine (`src/bond_engine`) is a plain Python package — FastAPI and
React are thin shells. Every financial function is reusable directly from
Python.

## Technology stack

- **Backend:** Python 3.11, FastAPI, Pydantic v2, NumPy, SciPy (`brentq`),
  Pandas (CSV loading), `decimal`-friendly float discipline with documented
  tolerances.
- **Frontend:** React 18, TypeScript, Vite, Recharts.
- **Tests:** pytest, Hypothesis (property tests), pytest-benchmark,
  QuantLib-Python (optional reference validation).
- **Deploy:** Dockerfile + docker-compose (API + nginx-served frontend).

## Financial methodology

- **Prices** are reported **per 100 units of face value** (percent of par).
- **Dirty price** = Σ CFᵢ · DFᵢ over future cash flows.
- **Constant-yield discounting** uses periodic compounding at the bond's
  coupon frequency: `DF = (1 + y/f)^(−t)`, where `t` is measured in coupon
  periods. The fraction of the current coupon period remaining is computed
  with the bond's day-count convention (street convention).
- **Zero-curve discounting** uses continuously compounded zero rates with
  linear interpolation on rates and flat endpoint extrapolation:
  `DF(t) = exp(−r(t)·t)`, `t` in years = coupon periods / frequency.
- **Clean price** = dirty price − accrued interest.
- **Accrued interest** = face · coupon · year-fraction from the last coupon
  boundary (or issue date) to settlement, using the bond's day count.
  Settlement on a coupon date accrues zero.
- **YTM** is solved with Brent's method (`scipy.optimize.brentq`) on
  dirty price, tolerance ~1e-10; convergence and price error are reported.
- **Duration:** Macaulay = Σ t·PV / Σ PV (t in years); modified =
  Macaulay / (1 + y/f).
- **Convexity:** exact second derivative of the periodic discount factor,
  `C = Σ s(s+1)·PV / (P·f²·(1+y/f)²)` with s in coupon periods; validated
  against central finite differences.
- **DV01** = dirty(y) − dirty(y + 1bp), per 100 face. Positive DV01 means
  the price falls when yields rise.
- **Elasticity** is a separate demand-side module (point / arc / log-log
  regression on supplied price–quantity observations). It never derives
  demand from cash flows or yields.

## Supported conventions

| Area | Supported |
|---|---|
| Bond types | FixedRate, ZeroCoupon (others rejected with a clear error) |
| Frequencies | Annual, Semiannual, Quarterly, Monthly |
| Day counts | ACT/ACT ISDA, ACT/ACT ICMA, ACT/360, ACT/365 Fixed, 30/360 US, 30E/360 European — plus aliases (ACT/365F, 30/360, 30E/360, ICMA, …) accepted everywhere |
| Business-day | Following, Modified Following, Preceding, Modified Preceding, Unadjusted |
| Calendars | None, WeekendsOnly, USSettlement (approx. federal holidays), TARGET |
| Schedules | Regular periods, short/long first & last coupons, forward/backward generation, EOM rules |

See `docs/financial_conventions.md` for formulas.

## Folder structure

See the repository tree — `src/bond_engine/` holds the engine,
`tests/` the suites, `data/` synthetic CSV/JSON, `scripts/` utilities,
`frontend/` the React app, `docs/` documentation.

## Installation

```bash
# Backend (Python 3.11+)
pip install -r requirements.txt
pip install -e .

# Dev/test extras
pip install pytest pytest-benchmark hypothesis QuantLib httpx python-multipart

# Frontend
cd frontend && npm install
```

## Local execution

```bash
# Terminal 1 — API
python -m bond_engine.main          # or: uvicorn bond_engine.main:app --port 8000

# Terminal 2 — frontend dev server (proxies /api -> :8000)
cd frontend && npm run dev          # http://localhost:5173
```

## Docker execution

```bash
docker compose up --build
# API:     http://localhost:8000  (Swagger: /docs)
# UI:      http://localhost:5173  (nginx serving the built React app)
```

## API examples

```bash
# Price a bond
curl -X POST http://localhost:8000/api/v1/bonds/price \
  -H 'Content-Type: application/json' \
  -d '{"bond":{"bond_id":"B1","coupon_rate":0.05,"issue_date":"2020-01-15",
       "settlement_date":"2024-07-15","maturity_date":"2030-01-15",
       "coupon_frequency":2,"day_count":"ACT/ACT ISDA"},"yield":0.04}'

# Yield to maturity
curl -X POST http://localhost:8000/api/v1/bonds/yield-to-maturity \
  -H 'Content-Type: application/json' \
  -d '{"bond":{...},"clean_price":102.42}'

# Risk analytics
curl -X POST http://localhost:8000/api/v1/bonds/risk \
  -H 'Content-Type: application/json' \
  -d '{"bond":{...},"yield":0.04}'
```

Full endpoint list: `GET /health`, `GET /api/v1/conventions`,
`POST /api/v1/bonds/{price,batch-price,cashflows,yield-to-maturity,risk}`,
`POST /api/v1/market-curves`, `POST /api/v1/analytics/elasticity`,
`POST /api/v1/data/upload`. Interactive docs at `/docs`.

## Sample data

`data/sample_bonds.csv`, `data/market_curves.csv`,
`data/demand_observations.csv`, `data/edge_cases.json` are **synthetic**,
generated deterministically by `scripts/generate_sample_data.py`
(seed = 20241204). Regenerate with:

```bash
python scripts/generate_sample_data.py
```

## Testing

```bash
python -m pytest tests -q            # all suites
python -m pytest tests -m "not reference"   # skip QuantLib-dependent tests
python -m pytest tests/performance -m benchmark
```

Suites: `unit`, `integration` (FastAPI TestClient), `edge_cases`,
`invariants` (the 13 required financial invariants), `property`
(Hypothesis), `reference` (QuantLib, auto-skipped if unavailable),
`performance`.

## Benchmarks

```bash
python scripts/run_benchmarks.py     # writes benchmark_results.json
```

See `docs/benchmark_report.md` for measured results.

## QuantLib reference validation

```bash
pip install QuantLib
python scripts/validate_reference.py
```

QuantLib is used **only** for independent cross-checks in tests/scripts —
the core engine does not depend on it and works without it.

## Limitations and assumptions

- **Coupon rate units:** `coupon_rate` accepts a decimal fraction (`0.05`)
  or a percentage (`5.0`, `"5%"`). Values with |x| > 1 are divided by 100;
  values in [0, 1] are used as-is. Normalization is applied exactly once.
- Only fixed-rate coupon and zero-coupon bonds. Floating-rate, callable and
  puttable bonds are rejected with `UnsupportedFeatureError` rather than
  silently mispriced.
- USSettlement/TARGET holiday sets are approximations suitable for
  demonstration; they are not authoritative SIFMA/ICMA calendars.
- Constant-yield discounting uses coupon-period counting (street
  convention). QuantLib's year-fraction discounting can differ by a few
  cents per 100 on some instruments — see `docs/benchmark_report.md`.
- Zero-coupon bonds report zero accrued interest (clean = dirty), a common
  quotation simplification.
- Prices are per 100 face value; face value is still honored in cash-flow
  computation and rescaled.
- Demand elasticity uses only caller-supplied (price, quantity) pairs.
