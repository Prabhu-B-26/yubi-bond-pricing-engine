# API reference

Base URL: `http://localhost:8000`. Interactive docs: `/docs` (Swagger).

All errors return JSON: `{"error": "<type>", "detail": "<message>"}` with
HTTP 422 for validation/domain errors.

## Meta

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness probe |
| GET | `/api/v1/conventions` | Supported enums and price basis |

## Bonds

### POST `/api/v1/bonds/price`

Price one bond. Body:

```json
{
  "bond": { BondSpec },
  "yield": 0.04,
  "curve": { "kind": "zero", "points": [{"tenor_years": 1, "zero_rate": 0.04}] }
}
```

Exactly one of `yield` or `curve` (kind `constant` also accepted via
`curve.yield`). Response: `dirty_price`, `clean_price`,
`accrued_interest`, `num_cashflows`, and per-cash-flow
`discount_factor`/`present_value`/`time_years` — all per 100 face.

### POST `/api/v1/bonds/batch-price`

`{"bonds": [BondSpec...], "yield": 0.04}` → array of price summaries
(max 500 bonds).

### POST `/api/v1/bonds/cashflows`

`{"bond": BondSpec}` → full schedule (period boundaries, adjusted payment
dates) plus every cash flow with coupon, principal, accrual fraction.

### POST `/api/v1/bonds/yield-to-maturity`

`{"bond": BondSpec, "clean_price": 102.4}` or `dirty_price`. Returns
`yield_to_maturity`, `price_error`, `converged`.

### POST `/api/v1/bonds/risk`

`{"bond": BondSpec, "yield": 0.04, "shocks_bp": [-100,0,100]}` →
duration (Macaulay/modified), convexity (analytical + numerical), DV01,
and scenario table.

## Market & analytics

### POST `/api/v1/market-curves`

`{"points": [{"tenor_years","zero_rate"}], "times": [...]}` → validates
the curve and optionally returns discount factors / interpolated rates.

### POST `/api/v1/analytics/elasticity`

`{"observations": [{"price","quantity","label"}], "method": "auto|point|arc|regression"}`
→ elasticity estimate with R², standard error, and assumptions.

### POST `/api/v1/data/upload`

Multipart file upload (`.csv`/`.json`, ≤5 MB). Content is sniffed:
bonds, yield-curve points, or demand observations. Returns the detected
`kind`, `count`, and parsed records. Nothing is persisted.

## BondSpec fields

`bond_id`*, `face_value` (default 100), `coupon_rate` (decimal `0.05` or
percent `5.0`; |x|>1 → /100),
`issue_date`*, `maturity_date`*, `settlement_date`, `coupon_frequency`
(1/2/4/12), `day_count`, `business_day_convention`, `calendar`,
`first_coupon_date`, `last_coupon_date`, `currency`, `bond_type`
(`FixedRate`|`ZeroCoupon`). `*` = required.
