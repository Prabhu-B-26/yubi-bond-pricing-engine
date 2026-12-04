/**
 * Normalize a coupon-rate input to a decimal fraction.
 *
 * Rule (mirrors the backend `normalize_coupon_rate`):
 *  - |x| > 1  -> interpreted as a percentage, divided by 100  (5.0 -> 0.05)
 *  - |x| <= 1 -> already a decimal fraction, used as-is      (0.05 -> 0.05)
 * Strings may carry a '%' suffix ("5%" -> 0.05).
 * Applied exactly once — never double-converted.
 */
export function normalizeCouponRate(value: number | string): number {
  if (typeof value === 'string') {
    const s = value.trim();
    const pct = s.endsWith('%');
    const num = Number(pct ? s.slice(0, -1).trim() : s);
    if (!Number.isFinite(num)) return NaN;
    return pct ? num / 100 : Math.abs(num) > 1 ? num / 100 : num;
  }
  return Math.abs(value) > 1 ? value / 100 : value;
}
