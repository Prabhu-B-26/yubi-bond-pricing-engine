export interface BondSpec {
  bond_id: string;
  face_value: number;
  coupon_rate: number;
  issue_date: string;
  settlement_date?: string | null;
  maturity_date: string;
  coupon_frequency: number;
  day_count: string;
  business_day_convention: string;
  calendar: string;
  first_coupon_date?: string | null;
  last_coupon_date?: string | null;
  currency: string;
  bond_type: string;
}

export interface DiscountedCashFlow {
  payment_date: string;
  amount: number;
  discount_factor: number;
  present_value: number;
  time_years: number;
}

export interface PriceResult {
  bond_id: string;
  settlement_date: string;
  currency: string;
  face_value: number;
  price_basis: string;
  dirty_price: number;
  clean_price: number;
  accrued_interest: number;
  yield_used: number | null;
  curve_description: string;
  num_cashflows: number;
  cashflows: DiscountedCashFlow[];
}

export interface CashflowRow {
  payment_date: string;
  unadjusted_date: string;
  coupon_amount: number;
  principal_amount: number;
  total_amount: number;
  period_start: string;
  period_end: string;
  accrual_fraction: number;
}

export interface RiskReport {
  duration: { macaulay_duration: number; modified_duration: number; frequency: number };
  convexity: { convexity: number; numerical_convexity: number | null };
  dv01: { dv01_per_bp: number; bump_bp: number };
  sensitivity: {
    base_yield: number;
    base_dirty_price: number;
    analytical_dv01: number;
    duration_estimate: number;
    scenarios: {
      shock_bp: number;
      shocked_yield: number;
      dirty_price: number;
      clean_price: number;
      price_change: number;
      pct_change: number;
    }[];
  };
}

export interface ElasticityResult {
  method: string;
  elasticity: number;
  observations_used: number;
  r_squared: number | null;
  standard_error: number | null;
  assumptions: string[];
}

export interface CurveInfo {
  kind: string;
  num_tenors: number;
  tenors: number[];
  rates: number[];
  discount_factors?: { t: number; df: number; zero_rate: number }[];
}
