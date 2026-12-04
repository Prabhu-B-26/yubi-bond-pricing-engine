# Financial conventions

## Price basis

All prices are **per 100 units of face value** (percent of par), consistent
across backend and frontend. Cash flows are computed on `face_value` then
scaled by `100 / face_value`.

## Day-count formulas

Let `d1 <= d2` be dates; fractions are year fractions.

| Convention | Formula |
|---|---|
| ACT/ACT ISDA | Σ over calendar-year segments: days_in_segment / days_in_that_year |
| ACT/ACT ICMA | (days in accrual / days in coupon period) / frequency |
| ACT/360 | actual days / 360 |
| ACT/365 Fixed | actual days / 365 (leap years still 365) |
| 30/360 US | 30·Δy + 30·Δm + Δd(US-adjusted) / 360; d1=31 or Feb-EOM→30; d2=31→30 only if d1=30 |
| 30E/360 | min(d,30) for both dates; 30·Δy + 30·Δm + Δd / 360 |

Common aliases are accepted everywhere (`ACT/365F`, `ACT/365`, `30/360`,
`30E/360`, `30/360 Bond Basis`, `30E/360 Eurobond`, `ACT/ACT-ICMA`,
`ICMA`, `ISDA`, …) — see `DAY_COUNT_ALIASES` in
`src/bond_engine/domain/enums.py`.

## Coupon-rate units

`coupon_rate` accepts a decimal fraction (`0.05`) or a percentage
(`5.0`, `"5%"`). Values with |x| > 1 are divided by 100; values in
[0, 1] are used as-is. Normalization is applied exactly once
(`normalize_coupon_rate` in `src/bond_engine/domain/models.py`) and is
shared by the REST API, CSV loader, and JSON loader.

## Coupon schedule

- Coupon dates are generated **backward from maturity** in steps of
  `12/frequency` months. If maturity is month-end, all dates are month-end.
- Without `first_coupon_date`, the first period (issue → first grid date)
  is naturally short or long.
- With `first_coupon_date`, that date becomes the first coupon boundary,
  producing an explicitly irregular first coupon.
- `last_coupon_date` may add an explicit final boundary.
- Payment dates are business-day adjusted; **accrual always uses
  unadjusted** period boundaries. Duplicate adjusted dates raise
  `ScheduleError`.

## Coupon amounts

`coupon = face_value · coupon_rate · year_fraction(period_start, period_end)`
with the bond's day count. For ICMA the full-period fraction is exactly
`1/frequency`; for ACT/365 Fixed it varies slightly with leap days — this
is correct convention behavior, not a bug.

## Discounting

### Constant yield (yield-to-maturity basis)

`DFᵢ = (1 + y/f)^(−tᵢ)` where `tᵢ` is the time to cash flow **i** measured
in coupon periods:

- `e` = fraction of the current coupon period elapsed at settlement
  (day-count based, clamped to [0,1]); settlement on a coupon date → e = 0.
- For a cash flow `k` coupon periods after the next coupon:
  `t = (k − 1) + (1 − e)`.
- Zero-coupon bonds: `t_years` from settlement to maturity via the day
  count (ICMA falls back to ISDA), `t_periods = t_years · f`.

### Zero curve

`DF(t) = exp(−r(t) · t)`, `t = t_periods / f` years, `r(t)` linear in
zero rates between tenors, flat extrapolation outside the range.

## Accrued interest

`accrued = face · coupon_rate · yf(prev_boundary, settlement)` where the
boundary is the latest schedule date `<= settlement` (issue date counts).
Zero-coupon bonds report `accrued = 0` (clean = dirty), a documented
quotation simplification.

## Analytics

- **Macaulay duration** = Σ t_years·PV / Σ PV.
- **Modified duration** = Macaulay / (1 + y/f).
- **Convexity** = Σ s(s+1)·PV / (P·f²·(1+y/f)²), s in coupon periods — the
  exact second derivative of `(1+y/f)^(−s)`, verified against central
  differences.
- **DV01** = P(y) − P(y + 1bp) per 100 face (positive = loses value when
  yields rise).
- **YTM** via `scipy.optimize.brentq`, bracket expanded until sign change;
  non-convergence raises `ConvergenceError` with diagnostics.

## Demand elasticity

`E = %ΔQ / %ΔP` estimated by point, midpoint-arc, or log-log OLS on
caller-supplied (price, quantity) observations. Assumptions are returned
with every result. It is unrelated to bond cash flows or yields.
