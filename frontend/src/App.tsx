import { useState } from 'react';
import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from 'recharts';
import { BondForm, DEFAULT_BOND, type BondFormState } from './components/BondForm';
import { normalizeCouponRate } from './utils';
import * as api from './services/api';
import type { BondSpec, CashflowRow, CurveInfo, ElasticityResult, PriceResult, RiskReport } from './types';

type Page = 'overview' | 'pricing' | 'cashflows' | 'curve' | 'risk' | 'elasticity' | 'batch';

const NAV: { id: Page; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'pricing', label: 'Bond Pricing' },
  { id: 'cashflows', label: 'Cash-Flow Analysis' },
  { id: 'curve', label: 'Market Data' },
  { id: 'risk', label: 'Risk Analytics' },
  { id: 'elasticity', label: 'Demand Analytics' },
  { id: 'batch', label: 'Batch Processing' },
];

function fmt(n: number | null | undefined, d = 4): string {
  if (n === null || n === undefined || Number.isNaN(n)) return '—';
  return n.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d });
}

export default function App() {
  const [page, setPage] = useState<Page>('overview');
  const [bond, setBond] = useState<BondSpec>(DEFAULT_BOND);
  const [yieldPct, setYieldPct] = useState('5.0');
  const [price, setPrice] = useState<PriceResult | null>(null);
  const [cashflows, setCashflows] = useState<CashflowRow[] | null>(null);
  const [risk, setRisk] = useState<RiskReport | null>(null);
  const [curve, setCurve] = useState<CurveInfo | null>(null);
  const [elasticity, setElasticity] = useState<ElasticityResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (fn: () => Promise<void>) => {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setBusy(false); }
  };

  const onBondSubmit = (s: BondFormState) => {
    setBond(s.bond); setYieldPct(s.yieldPct);
    const y = parseFloat(s.yieldPct) / 100;
    run(async () => {
      const p = await api.priceBond({ bond: s.bond, yield: y });
      setPrice(p);
      setRisk(await api.getRisk(s.bond, y).catch(() => null));
      const cf = await api.getCashflows(s.bond);
      setCashflows(cf.cashflows);
    });
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>Yubi Bond Engine</h1>
        <div className="sub">High-precision pricing</div>
        {NAV.map((n) => (
          <button key={n.id} className={`nav-btn ${page === n.id ? 'active' : ''}`} onClick={() => setPage(n.id)}>
            {n.label}
          </button>
        ))}
      </aside>
      <main className="main">
        {error && <div className="error-box">{error}</div>}
        {page === 'overview' && <Overview price={price} risk={risk} />}
        {page === 'pricing' && (
          <PricingPage
            bond={bond} yieldPct={yieldPct} price={price} busy={busy}
            onSubmit={onBondSubmit}
            onYieldChange={setYieldPct}
            onReprice={() => run(async () => {
              const y = parseFloat(yieldPct) / 100;
              setPrice(await api.priceBond({ bond, yield: y }));
              setRisk(await api.getRisk(bond, y).catch(() => null));
            })}
          />
        )}
        {page === 'cashflows' && <CashflowsPage bond={bond} cashflows={cashflows} onLoad={() => run(async () => {
          const cf = await api.getCashflows(bond); setCashflows(cf.cashflows);
        })} />}
        {page === 'curve' && <CurvePage curve={curve} setCurve={setCurve} run={run} />}
        {page === 'risk' && <RiskPage risk={risk} bond={bond} yieldPct={yieldPct} onCompute={() => run(async () => {
          const y = parseFloat(yieldPct) / 100;
          setRisk(await api.getRisk(bond, y));
        })} />}
        {page === 'elasticity' && <ElasticityPage result={elasticity} setResult={setElasticity} run={run} />}
        {page === 'batch' && <BatchPage run={run} />}
      </main>
    </div>
  );
}

function Overview({ price, risk }: { price: PriceResult | null; risk: RiskReport | null }) {
  return (
    <div>
      <h2 className="page-title">Overview</h2>
      <p className="page-sub">Yubi Engineering Campus Challenge — high-precision bond pricing engine.</p>
      <div className="grid grid-3">
        <div className="card"><h3>Engine</h3><div className="kpi">Deterministic</div><div className="muted">No database, no external APIs. All calculations in-memory.</div></div>
        <div className="card"><h3>Conventions</h3><div className="kpi">6 day-counts</div><div className="muted">ACT/ACT ISDA & ICMA, ACT/360, ACT/365, 30/360 US, 30E/360</div></div>
        <div className="card"><h3>Analytics</h3><div className="kpi">Full stack</div><div className="muted">Clean/dirty price, YTM, duration, convexity, DV01, scenarios, elasticity</div></div>
      </div>
      {price && (
        <div className="grid grid-3" style={{ marginTop: 16 }}>
          <div className="card"><h3>Last Clean Price</h3><div className="kpi">{fmt(price.clean_price, 4)}</div><div className="muted">per 100 face · {price.bond_id}</div></div>
          <div className="card"><h3>Dirty Price</h3><div className="kpi">{fmt(price.dirty_price, 4)}</div><div className="muted">incl. accrued {fmt(price.accrued_interest, 4)}</div></div>
          <div className="card"><h3>Modified Duration</h3><div className="kpi">{risk ? fmt(risk.duration.modified_duration, 3) : '—'}</div><div className="muted">years</div></div>
        </div>
      )}
    </div>
  );
}

function PricingPage({ bond, yieldPct, price, busy, onSubmit, onYieldChange, onReprice }: {
  bond: BondSpec; yieldPct: string; price: PriceResult | null; busy: boolean;
  onSubmit: (s: BondFormState) => void; onYieldChange: (v: string) => void; onReprice: () => void;
}) {
  return (
    <div>
      <h2 className="page-title">Bond Pricing</h2>
      <p className="page-sub">Enter a bond spec and yield to compute clean/dirty price and accrued interest.</p>
      <div className="card"><BondForm initial={bond} onSubmit={onSubmit} submitLabel={busy ? 'Calculating…' : 'Price Bond'} /></div>
      {price && (
        <div style={{ marginTop: 16 }}>
          <div className="grid grid-3">
            <div className="card"><h3>Clean Price</h3><div className="kpi" style={{ color: 'var(--green)' }}>{fmt(price.clean_price)}</div><div className="muted">per 100 face</div></div>
            <div className="card"><h3>Dirty Price</h3><div className="kpi">{fmt(price.dirty_price)}</div><div className="muted">clean + accrued</div></div>
            <div className="card"><h3>Accrued Interest</h3><div className="kpi">{fmt(price.accrued_interest)}</div><div className="muted">settlement {price.settlement_date}</div></div>
          </div>
          <div className="card" style={{ marginTop: 16 }}>
            <h3>Reprice at different yield (%)</h3>
            <div className="row" style={{ maxWidth: 320 }}>
              <input type="number" step="0.01" value={yieldPct} onChange={(e) => onYieldChange(e.target.value)} />
              <button className="secondary" onClick={onReprice} disabled={busy}>Reprice</button>
            </div>
            <p className="muted" style={{ marginTop: 8 }}>{price.num_cashflows} cash flows · {price.curve_description}</p>
          </div>
        </div>
      )}
    </div>
  );
}

function CashflowsPage({ bond, cashflows, onLoad }: { bond: BondSpec; cashflows: CashflowRow[] | null; onLoad: () => void }) {
  return (
    <div>
      <h2 className="page-title">Cash-Flow Analysis</h2>
      <p className="page-sub">Projected coupon and principal payments for {bond.bond_id}.</p>
      <button className="secondary" onClick={onLoad}>Load / Refresh Cash Flows</button>
      {cashflows && (
        <div className="card" style={{ marginTop: 16, overflowX: 'auto' }}>
          <table>
            <thead><tr><th>Date</th><th>Coupon</th><th>Principal</th><th>Total</th><th>Period</th><th>Accrual Frac</th></tr></thead>
            <tbody>
              {cashflows.map((c, i) => (
                <tr key={i}>
                  <td>{c.payment_date}</td>
                  <td>{fmt(c.coupon_amount, 4)}</td>
                  <td>{fmt(c.principal_amount, 2)}</td>
                  <td>{fmt(c.total_amount, 4)}</td>
                  <td className="muted">{c.period_start} → {c.period_end}</td>
                  <td>{fmt(c.accrual_fraction, 6)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function CurvePage({ curve, setCurve, run }: { curve: CurveInfo | null; setCurve: (c: CurveInfo) => void; run: (f: () => Promise<void>) => void }) {
  const [tenors, setTenors] = useState('0.5,1,2,3,5,7,10,15,20,30');
  const [rates, setRates] = useState('4.0,4.1,4.3,4.4,4.6,4.8,4.9,5.0,5.05,5.1,5.15');
  const load = () => run(async () => {
    const t = tenors.split(',').map(Number);
    const r = rates.split(',').map(Number).map((x) => x / 100);
    setCurve(await api.getCurve(t.map((tenor_years, i) => ({ tenor_years, zero_rate: r[i] })), t));
  });
  const chartData = curve?.discount_factors?.map((d) => ({ t: d.t, df: d.df, rate: d.zero_rate })) ?? [];
  return (
    <div>
      <h2 className="page-title">Market Data — Yield Curve</h2>
      <p className="page-sub">Synthetic zero curve with linear interpolation on zero rates (flat extrapolation).</p>
      <div className="card">
        <label>Tenors (years, comma-separated)</label>
        <input value={tenors} onChange={(e) => setTenors(e.target.value)} />
        <label>Zero rates (% , comma-separated)</label>
        <input value={rates} onChange={(e) => setRates(e.target.value)} />
        <button className="primary" onClick={load}>Build Curve</button>
      </div>
      {curve && (
        <div className="grid grid-2" style={{ marginTop: 16 }}>
          <div className="card">
            <h3>Zero Rates (%)</h3>
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={curve.tenors.map((t, i) => ({ t, rate: curve.rates[i] * 100 }))}>
                <CartesianGrid stroke="#2c3650" /><XAxis dataKey="t" stroke="#8b96ab" /><YAxis stroke="#8b96ab" unit="%" />
                <Tooltip /><Line type="monotone" dataKey="rate" stroke="#4f8cff" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <div className="card">
            <h3>Discount Factors</h3>
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={chartData}>
                <CartesianGrid stroke="#2c3650" /><XAxis dataKey="t" stroke="#8b96ab" /><YAxis stroke="#8b96ab" />
                <Tooltip /><Legend />
                <Line type="monotone" dataKey="df" stroke="#3ecf8e" dot={false} name="DF" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}

function RiskPage({ risk, bond, yieldPct, onCompute }: { risk: RiskReport | null; bond: BondSpec; yieldPct: string; onCompute: () => void }) {
  const scenData = risk?.sensitivity.scenarios.map((s) => ({ shock: s.shock_bp, price: s.dirty_price })) ?? [];
  return (
    <div>
      <h2 className="page-title">Risk Analytics</h2>
      <p className="page-sub">Duration, convexity, DV01 and yield-shock scenarios for {bond.bond_id} at {yieldPct}%.{' '}
        <button className="secondary" onClick={onCompute}>Compute / Refresh</button></p>
      {risk && (
        <>
          <div className="grid grid-3">
            <div className="card"><h3>Macaulay Duration</h3><div className="kpi">{fmt(risk.duration.macaulay_duration, 3)}</div><div className="muted">years</div></div>
            <div className="card"><h3>Modified Duration</h3><div className="kpi">{fmt(risk.duration.modified_duration, 3)}</div><div className="muted">years</div></div>
            <div className="card"><h3>Convexity</h3><div className="kpi">{fmt(risk.convexity.convexity, 2)}</div><div className="muted">num: {risk.convexity.numerical_convexity ? fmt(risk.convexity.numerical_convexity, 2) : '—'}</div></div>
            <div className="card"><h3>DV01</h3><div className="kpi">{fmt(risk.dv01.dv01_per_bp, 5)}</div><div className="muted">per 100 face per +1bp</div></div>
            <div className="card"><h3>Base Dirty Price</h3><div className="kpi">{fmt(risk.sensitivity.base_dirty_price, 4)}</div><div className="muted">at y = {fmt(risk.sensitivity.base_yield * 100, 3)}%</div></div>
          </div>
          <div className="card" style={{ marginTop: 16 }}>
            <h3>Price Sensitivity to Yield Shocks</h3>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={scenData}>
                <CartesianGrid stroke="#2c3650" /><XAxis dataKey="shock" stroke="#8b96ab" label={{ value: 'Shock (bp)', fill: '#8b96ab' }} />
                <YAxis stroke="#8b96ab" /><Tooltip /><Line type="monotone" dataKey="price" stroke="#ff6b6b" dot={false} name="Dirty Price" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
      {!risk && <p className="muted">Run a pricing calculation first, or click Compute.</p>}
    </div>
  );
}

function ElasticityPage({ result, setResult, run }: { result: ElasticityResult | null; setResult: (r: ElasticityResult) => void; run: (f: () => Promise<void>) => void }) {
  const [text, setText] = useState('100,10\n105,9.4\n95,10.8\n110,8.9\n90,11.5\n115,8.2');
  const [method, setMethod] = useState('auto');
  const compute = () => run(async () => {
    const obs = text.trim().split('\n').map((l) => {
      const [price, quantity] = l.split(',').map(Number);
      return { price, quantity };
    }).filter((o) => Number.isFinite(o.price) && Number.isFinite(o.quantity));
    setResult(await api.getElasticity(obs, method));
  });
  const scatter = text.trim().split('\n').map((l) => {
    const [price, quantity] = l.split(',').map(Number);
    return { price, quantity };
  }).filter((o) => Number.isFinite(o.price) && Number.isFinite(o.quantity));
  return (
    <div>
      <h2 className="page-title">Demand Analytics — Price Elasticity</h2>
      <p className="page-sub">Estimate elasticity of demand from (price, quantity) observations. One pair per line: price,quantity.</p>
      <div className="grid grid-2">
        <div className="card">
          <label>Observations (price, quantity per line)</label>
          <textarea value={text} onChange={(e) => setText(e.target.value)} rows={10} style={{ width: '100%', background: 'var(--panel2)', color: 'var(--text)', border: '1px solid var(--border)', borderRadius: 8, padding: 10, fontFamily: 'monospace' }} />
          <div className="row" style={{ marginTop: 12, alignItems: 'end' }}>
            <div>
              <label>Method</label>
              <select value={method} onChange={(e) => setMethod(e.target.value)}>
                <option value="auto">Auto</option><option value="point">Point</option>
                <option value="arc">Arc</option><option value="regression">Log-log Regression</option>
              </select>
            </div>
            <button className="primary" onClick={compute}>Estimate</button>
          </div>
        </div>
        <div className="card">
          <h3>Price vs Quantity</h3>
          <ResponsiveContainer width="100%" height={260}>
            <ScatterChart>
              <CartesianGrid stroke="#2c3650" /><XAxis dataKey="price" stroke="#8b96ab" name="Price" />
              <YAxis dataKey="quantity" stroke="#8b96ab" name="Quantity" /><Tooltip cursor={{ strokeDasharray: '3 3' }} />
              <Scatter data={scatter} fill="#4f8cff" />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>
      {result && (
        <div className="grid grid-3" style={{ marginTop: 16 }}>
          <div className="card"><h3>Elasticity</h3><div className="kpi">{fmt(result.elasticity, 3)}</div><div className="muted">method: {result.method}</div></div>
          <div className="card"><h3>R²</h3><div className="kpi">{result.r_squared === null ? '—' : fmt(result.r_squared, 4)}</div><div className="muted">{result.observations_used} observations used</div></div>
          <div className="card"><h3>Std. Error</h3><div className="kpi">{result.standard_error === null ? '—' : fmt(result.standard_error, 4)}</div></div>
        </div>
      )}
      {result && (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Assumptions</h3>
          <ul className="muted">{result.assumptions.map((a, i) => <li key={i}>{a}</li>)}</ul>
        </div>
      )}
    </div>
  );
}

interface ParsedRow {
  bond?: BondSpec;
  error?: string;
  raw: string;
}

function parseBatchCsv(text: string): ParsedRow[] {
  const lines = text.split('\n').map((l) => l.trim()).filter((l) => l.length > 0);
  if (lines.length === 0) return [];
  // skip header row if present (contains column names, not a date-led row)
  const start = /bond_?id|coupon/i.test(lines[0]) && !/^\d{4}-\d{2}-\d{2}/.test(lines[0]) ? 1 : 0;
  const out: ParsedRow[] = [];
  const isoDate = (s: string) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s));
  for (let i = start; i < lines.length; i++) {
    const raw = lines[i];
    const c = raw.split(',').map((x) => x.trim());
    const fail = (msg: string) => out.push({ error: `row ${i + 1}: ${msg}`, raw });
    if (c.length < 5) { fail('expected at least 5 columns (bond_id,coupon_rate,issue,maturity,...)'); continue; }
    const [bond_id, couponStr, issue, settlement, maturity, freqStr, dc] = c;
    if (!bond_id) { fail('missing bond_id'); continue; }
    const coupon_rate = normalizeCouponRate(couponStr);
    if (!Number.isFinite(coupon_rate) || coupon_rate < 0 || coupon_rate > 1) { fail(`invalid coupon_rate '${couponStr}' (use decimal 0.05 or percent 5)`); continue; }
    if (!isoDate(issue)) { fail(`invalid issue_date '${issue}'`); continue; }
    if (!isoDate(maturity)) { fail(`invalid maturity_date '${maturity}'`); continue; }
    if (settlement && !isoDate(settlement)) { fail(`invalid settlement_date '${settlement}'`); continue; }
    const coupon_frequency = freqStr ? Number(freqStr) : 2;
    if (![1, 2, 4, 12].includes(coupon_frequency)) { fail(`invalid coupon_frequency '${freqStr}'`); continue; }
    out.push({
      raw,
      bond: {
        bond_id, face_value: 100, coupon_rate,
        issue_date: issue, settlement_date: settlement || null, maturity_date: maturity,
        coupon_frequency, day_count: dc || 'ACT/ACT ISDA',
        business_day_convention: 'Modified Following', calendar: 'WeekendsOnly',
        currency: 'USD', bond_type: coupon_rate === 0 ? 'ZeroCoupon' : 'FixedRate',
      } as BondSpec,
    });
  }
  return out;
}

function BatchPage({ run }: { run: (f: () => Promise<void>) => void }) {
  const [result, setResult] = useState<api.BatchPriceResponse | null>(null);
  const [parseErrors, setParseErrors] = useState<string[]>([]);
  const [fileName, setFileName] = useState('');
  const [yieldPct, setYieldPct] = useState('5.0');
  const [csvText, setCsvText] = useState('');

  const priceRows = () => run(async () => {
    const parsed = parseBatchCsv(csvText);
    const valid = parsed.filter((p) => p.bond).map((p) => p.bond as BondSpec);
    const rowErrors = parsed.filter((p) => p.error).map((p) => p.error as string);
    setParseErrors(rowErrors);
    if (valid.length === 0) {
      setResult(null);
      return;
    }
    const res = await api.batchPrice({ bonds: valid, yield: parseFloat(yieldPct) / 100 });
    // merge client-side parse errors into the error list for a single view
    setResult({ ...res, errors: [...res.errors, ...rowErrors.map((e, i) => ({ index: -1 - i, bond_id: '', error: e }))] });
  });

  return (
    <div>
      <h2 className="page-title">Batch Processing</h2>
      <p className="page-sub">Upload a CSV/JSON file via the API, or paste bond rows (bond_id,coupon_rate,issue,settlement,maturity,frequency,day_count) and price them all.</p>
      <div className="card">
        <label>CSV rows (header optional)</label>
        <textarea value={csvText} onChange={(e) => setCsvText(e.target.value)} rows={8} style={{ width: '100%', background: 'var(--panel2)', color: 'var(--text)', border: '1px solid var(--border)', borderRadius: 8, padding: 10, fontFamily: 'monospace' }} placeholder={'BOND-A,0.05,2020-01-15,2024-07-15,2030-01-15,2,ACT/ACT ISDA'} />
        <div className="row" style={{ marginTop: 12, maxWidth: 400 }}>
          <div><label>Yield (%)</label><input type="number" value={yieldPct} onChange={(e) => setYieldPct(e.target.value)} /></div>
          <button className="primary" onClick={priceRows}>Price Batch</button>
        </div>
        <label style={{ marginTop: 16 }}>Or upload file (validated by /api/v1/data/upload)</label>
        <input type="file" accept=".csv,.json" onChange={async (e) => {
          const f = e.target.files?.[0];
          if (!f) return;
          setFileName(f.name);
          const res = await api.uploadFile(f);
          alert(`Parsed ${res.count} ${res.kind} records from ${f.name}`);
        }} />
        {fileName && <p className="muted">Last upload: {fileName}</p>}
      </div>
      {result && (
        <div style={{ marginTop: 16 }}>
          <div className="grid grid-3">
            <div className="card"><h3>Total Bonds</h3><div className="kpi">{result.total}</div></div>
            <div className="card"><h3>Succeeded</h3><div className="kpi" style={{ color: 'var(--green)' }}>{result.succeeded}</div></div>
            <div className="card"><h3>Failed</h3><div className="kpi" style={{ color: result.failed > 0 ? 'var(--red)' : 'var(--text)' }}>{result.failed}</div></div>
          </div>
          <p className="muted" style={{ marginTop: 8 }}>Processed in {fmt(result.elapsed_ms, 1)} ms{parseErrors.length > 0 ? ` · ${parseErrors.length} row(s) skipped client-side` : ''}</p>
          {result.results.length > 0 && (
            <div className="card" style={{ marginTop: 8, overflowX: 'auto' }}>
              <h3>Results</h3>
              <table>
                <thead><tr><th>Bond</th><th>Clean</th><th>Dirty</th><th>Accrued</th><th>Yield</th><th>Cashflows</th></tr></thead>
                <tbody>
                  {result.results.map((r) => (
                    <tr key={r.bond_id}>
                      <td>{r.bond_id}</td><td>{fmt(r.clean_price, 4)}</td>
                      <td>{fmt(r.dirty_price, 4)}</td><td>{fmt(r.accrued_interest, 4)}</td>
                      <td>{r.yield_used === null ? '—' : `${fmt(r.yield_used * 100, 3)}%`}</td>
                      <td>{r.num_cashflows}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {result.errors.length > 0 && (
            <div className="card" style={{ marginTop: 8 }}>
              <h3>Errors</h3>
              <ul className="muted" style={{ margin: 0, paddingLeft: 18 }}>
                {result.errors.map((e, i) => (
                  <li key={i}>{e.bond_id ? `${e.bond_id}: ` : ''}{e.error}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
