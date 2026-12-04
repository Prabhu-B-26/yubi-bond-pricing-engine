# Architecture

## Layers

1. **API layer** (`src/bond_engine/api/`): FastAPI routers + Pydantic
   schemas. Routes are thin — they translate HTTP payloads into domain
   objects (`Bond`, `CurvePoint`, `DemandObservation`) and serialize
   results. All domain errors map to consistent JSON error responses.
2. **Services** (`services/`): orchestration — validation → schedule →
   pricing → analytics. No HTTP concerns.
3. **Core engine** (domain, conventions, schedules, market_data, pricing,
   analytics): pure Python, no FastAPI/React imports. Reusable as a library.
4. **Data layer** (`data_loader/`): CSV/JSON parsing into domain objects.
   No database anywhere; files are optional inputs.

## Request flow (POST /api/v1/bonds/price)

```
BondSpec (pydantic) → spec_to_bond → Bond
  → validate_bond (input_validation)
  → generate_schedule (schedules/generator)
  → price_bond (pricing/bond_pricer)
       ├─ build_cashflows (schedules/cashflows)
       ├─ accrued_interest
       └─ discount each CF: constant yield (periodic compounding)
          or ZeroCurve (exp(-r(t)·t), linear zero-rate interpolation)
  → PriceResult {dirty, clean, accrued, discounted CFs}
```

## Key design decisions

- **Coupon-period discounting** for constant yields (street convention):
  `DF = (1+y/f)^(-t_periods)`; the current-period fraction uses the bond's
  day-count convention.
- **Year fractions** are computed by six dedicated day-count functions —
  no generic approximation.
- **Schedules** are generated backward from maturity with EOM awareness;
  an explicit `first_coupon_date` produces long/short first coupons.
- **Validation** happens before any math; unsupported bond types raise
  `UnsupportedFeatureError`.
- **Numerics:** float64 throughout (prices ~1e2, errors ~1e-10 are far
  below any market-relevant precision). Decimal is unnecessary at this
  scale; YTM convergence is verified by repricing (< 1e-6 price error).
- **Elasticity** is deliberately isolated in `analytics/elasticity.py` and
  consumes only (price, quantity) observations.

## Why no database

Challenge constraint + the workload is stateless batch computation.
Uploads are parsed in memory; nothing persists across restarts.
