import { useState } from 'react';
import type { BondSpec } from '../types';
import { normalizeCouponRate } from '../utils';

export interface BondFormState {
  bond: BondSpec;
  yieldPct: string;
}

const DAY_COUNTS = ['ACT/ACT ISDA', 'ACT/ACT ICMA', 'ACT/360', 'ACT/365 Fixed', '30/360 US', '30E/360 European'];
const BDC = ['Following', 'Modified Following', 'Preceding', 'Modified Preceding', 'Unadjusted'];
const CALENDARS = ['None', 'WeekendsOnly', 'USSettlement', 'TARGET'];
const FREQS = [
  { v: 1, l: 'Annual' },
  { v: 2, l: 'Semiannual' },
  { v: 4, l: 'Quarterly' },
  { v: 12, l: 'Monthly' },
];

export const DEFAULT_BOND: BondSpec = {
  bond_id: 'BOND-001',
  face_value: 100,
  coupon_rate: 0.05,
  issue_date: '2020-01-15',
  settlement_date: '2024-07-15',
  maturity_date: '2030-01-15',
  coupon_frequency: 2,
  day_count: 'ACT/ACT ISDA',
  business_day_convention: 'Modified Following',
  calendar: 'WeekendsOnly',
  currency: 'USD',
  bond_type: 'FixedRate',
};

export function BondForm({
  initial,
  onSubmit,
  submitLabel = 'Calculate',
}: {
  initial?: BondSpec;
  onSubmit: (state: BondFormState) => void;
  submitLabel?: string;
}) {
  const [b, setB] = useState<BondSpec>(initial ?? DEFAULT_BOND);
  const [yieldPct, setYieldPct] = useState('5.0');
  const set = <K extends keyof BondSpec>(k: K, v: BondSpec[K]) => setB((p) => ({ ...p, [k]: v }));

  return (
    <div>
      <div className="row">
        <div>
          <label>Bond ID</label>
          <input value={b.bond_id} onChange={(e) => set('bond_id', e.target.value)} />
        </div>
        <div>
          <label>Face Value</label>
          <input type="number" value={b.face_value} onChange={(e) => set('face_value', +e.target.value)} />
        </div>
        <div>
          <label>Coupon Rate (% or decimal, e.g. 5 or 0.05)</label>
          <input type="number" step="0.001" value={b.coupon_rate} onChange={(e) => set('coupon_rate', +e.target.value)} />
        </div>
      </div>
      <div className="row">
        <div>
          <label>Issue Date</label>
          <input type="date" value={b.issue_date} onChange={(e) => set('issue_date', e.target.value)} />
        </div>
        <div>
          <label>Settlement Date</label>
          <input type="date" value={b.settlement_date ?? ''} onChange={(e) => set('settlement_date', e.target.value || null)} />
        </div>
        <div>
          <label>Maturity Date</label>
          <input type="date" value={b.maturity_date} onChange={(e) => set('maturity_date', e.target.value)} />
        </div>
      </div>
      <div className="row">
        <div>
          <label>Frequency</label>
          <select value={b.coupon_frequency} onChange={(e) => set('coupon_frequency', +e.target.value)}>
            {FREQS.map((f) => <option key={f.v} value={f.v}>{f.l}</option>)}
          </select>
        </div>
        <div>
          <label>Day Count</label>
          <select value={b.day_count} onChange={(e) => set('day_count', e.target.value)}>
            {DAY_COUNTS.map((d) => <option key={d}>{d}</option>)}
          </select>
        </div>
        <div>
          <label>Business Day Conv.</label>
          <select value={b.business_day_convention} onChange={(e) => set('business_day_convention', e.target.value)}>
            {BDC.map((d) => <option key={d}>{d}</option>)}
          </select>
        </div>
        <div>
          <label>Calendar</label>
          <select value={b.calendar} onChange={(e) => set('calendar', e.target.value)}>
            {CALENDARS.map((c) => <option key={c}>{c}</option>)}
          </select>
        </div>
      </div>
      <div className="row">
        <div>
          <label>First Coupon Date (optional)</label>
          <input type="date" value={b.first_coupon_date ?? ''} onChange={(e) => set('first_coupon_date', e.target.value || null)} />
        </div>
        <div>
          <label>Last Coupon Date (optional)</label>
          <input type="date" value={b.last_coupon_date ?? ''} onChange={(e) => set('last_coupon_date', e.target.value || null)} />
        </div>
        <div>
          <label>Bond Type</label>
          <select value={b.bond_type} onChange={(e) => set('bond_type', e.target.value)}>
            <option>FixedRate</option>
            <option>ZeroCoupon</option>
          </select>
        </div>
        <div>
          <label>Yield (%)</label>
          <input type="number" step="0.01" value={yieldPct} onChange={(e) => setYieldPct(e.target.value)} />
        </div>
      </div>
      <button className="primary" onClick={() => {
        // normalize coupon once: percent (>1) -> decimal; decimals pass through
        const normalized = { ...b, coupon_rate: normalizeCouponRate(b.coupon_rate) };
        onSubmit({ bond: normalized, yieldPct });
      }}>{submitLabel}</button>
    </div>
  );
}
