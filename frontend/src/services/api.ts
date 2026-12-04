import type { BondSpec, CashflowRow, CurveInfo, ElasticityResult, PriceResult, RiskReport } from '../types';

const BASE = '/api/v1';

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export interface PricePayload {
  bond: BondSpec;
  yield?: number;
  curve?: { kind: 'zero'; points: { tenor_years: number; zero_rate: number }[] };
}

export function priceBond(payload: PricePayload): Promise<PriceResult> {
  return post('/bonds/price', payload);
}

export function batchPrice(payload: { bonds: BondSpec[]; yield?: number }): Promise<{
  count: number;
  results: { bond_id: string; clean_price: number; dirty_price: number; accrued_interest: number; num_cashflows: number }[];
}> {
  return post('/bonds/batch-price', payload);
}

export function getCashflows(bond: BondSpec): Promise<{ schedule: unknown; cashflows: CashflowRow[] }> {
  return post('/bonds/cashflows', { bond });
}

export function getYTM(bond: BondSpec, cleanPrice: number): Promise<{ yield_to_maturity: number; converged: boolean; price_error: number }> {
  return post('/bonds/yield-to-maturity', { bond, clean_price: cleanPrice });
}

export function getRisk(bond: BondSpec, yield_: number): Promise<RiskReport> {
  return post('/bonds/risk', { bond, yield: yield_ });
}

export function getCurve(points: { tenor_years: number; zero_rate: number }[], times?: number[]): Promise<CurveInfo> {
  return post('/market-curves', { points, times });
}

export function getElasticity(
  observations: { price: number; quantity: number; label?: string }[],
  method = 'auto'
): Promise<ElasticityResult> {
  return post('/analytics/elasticity', { observations, method });
}

export async function uploadFile(file: File): Promise<{ kind: string; count: number }> {
  const fd = new FormData();
  fd.append('file', file);
  const res = await fetch(`${BASE}/data/upload`, { method: 'POST', body: fd });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}
