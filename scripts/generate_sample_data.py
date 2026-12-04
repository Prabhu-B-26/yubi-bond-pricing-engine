"""Generate reproducible synthetic sample data (fixed seed)."""

from __future__ import annotations

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

SEED = 20241204
rng = random.Random(SEED)


def iso(d: date) -> str:
    return d.isoformat()


def add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def make_bond_row(bond_id, coupon, freq, issue, maturity, settle, dc="ACT/ACT ISDA",
                  bdc="Modified Following", cal="WeekendsOnly", first=None, last=None,
                  btype="FixedRate", fv=100.0, ccy="USD"):
    return {
        "bond_id": bond_id,
        "face_value": fv,
        "coupon_rate": coupon,
        "issue_date": iso(issue),
        "settlement_date": iso(settle),
        "maturity_date": iso(maturity),
        "coupon_frequency": freq,
        "day_count": dc,
        "business_day_convention": bdc,
        "calendar": cal,
        "first_coupon_date": iso(first) if first else "",
        "last_coupon_date": iso(last) if last else "",
        "currency": ccy,
        "bond_type": btype,
    }


def main() -> None:
    bonds = []
    base_issue = date(2019, 1, 15)
    settle = date(2024, 7, 15)

    specs = [
        # id, coupon, freq, maturity offset years, day count
        ("SYN-ANNUAL-01", 0.045, 1, 10, "ACT/ACT ISDA"),
        ("SYN-SEMI-01", 0.050, 2, 8, "ACT/ACT ICMA"),
        ("SYN-QUARTERLY-01", 0.035, 4, 5, "30/360 US"),
        ("SYN-MONTHLY-01", 0.028, 12, 3, "ACT/360"),
        ("SYN-ZERO-01", 0.0, 1, 7, "ACT/365 Fixed"),
        ("SYN-SHORT-01", 0.060, 2, 2, "ACT/ACT ISDA"),
        ("SYN-LONG-01", 0.042, 2, 20, "ACT/ACT ISDA"),
        ("SYN-LEAP-01", 0.050, 2, 6, "ACT/ACT ISDA"),
        ("SYN-PREMIUM-01", 0.080, 2, 10, "30E/360 European"),
        ("SYN-DISCOUNT-01", 0.020, 4, 4, "ACT/360"),
    ]
    for i, (bid, cpn, freq, yrs, dc) in enumerate(specs):
        issue = base_issue + timedelta(days=rng.randint(0, 30))
        maturity = add_years(issue, yrs)
        btype = "ZeroCoupon" if cpn == 0.0 else "FixedRate"
        row = make_bond_row(bid, cpn, freq, issue, maturity, settle, dc=dc, btype=btype)
        if bid == "SYN-LEAP-01":
            row["issue_date"] = "2020-02-29"
            row["maturity_date"] = "2026-02-28"
            row["settlement_date"] = "2024-02-29"
        if bid == "SYN-SEMI-01":
            row["first_coupon_date"] = iso(date(2019, 4, 20))  # long first coupon
        bonds.append(row)

    with open(DATA / "sample_bonds.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(bonds[0].keys()))
        w.writeheader()
        w.writerows(bonds)

    # Yield curve (synthetic, clearly labeled)
    tenors = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30]
    base = 0.035
    points = []
    import math
    for t in tenors:
        r = base + 0.006 * math.log(t + 0.5) + 0.0005 * math.sin(t * 1.7)
        points.append({"tenor_years": t, "zero_rate": round(r, 6)})
    with open(DATA / "market_curves.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["tenor_years", "zero_rate"])
        w.writeheader()
        w.writerows(points)
    with open(DATA / "market_curves.json", "w", encoding="utf-8") as fh:
        json.dump({"description": "SYNTHETIC curve - not real market data", "points": points}, fh, indent=2)

    # Demand observations (synthetic): Q = A * P^elasticity with noise
    obs = []
    for i in range(40):
        p = 90 + i * 1.0 + rng.uniform(-2, 2)
        q = 1200 * (p / 100.0) ** -1.4 * (1 + rng.uniform(-0.03, 0.03))
        obs.append({"price": round(p, 2), "quantity": round(q, 2), "label": f"obs-{i:02d}"})
    with open(DATA / "demand_observations.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["price", "quantity", "label"])
        w.writeheader()
        w.writerows(obs)

    # Edge cases JSON
    edge = {
        "description": "Edge-case bond specifications for validation testing",
        "cases": [
            {"name": "negative_face", "bond": make_bond_row("EDGE-NEG", 0.05, 2, date(2020,1,1), date(2030,1,1), date(2024,1,1), fv=-100)},
            {"name": "bad_coupon", "bond": make_bond_row("EDGE-CPN", -0.05, 2, date(2020,1,1), date(2030,1,1), date(2024,1,1))},
            {"name": "maturity_before_issue", "bond": make_bond_row("EDGE-MAT", 0.05, 2, date(2030,1,1), date(2020,1,1), date(2024,1,1))},
            {"name": "settlement_after_maturity", "bond": make_bond_row("EDGE-SET", 0.05, 2, date(2020,1,1), date(2025,1,1), date(2026,1,1))},
            {"name": "unsupported_callable", "bond": make_bond_row("EDGE-CALL", 0.05, 2, date(2020,1,1), date(2030,1,1), date(2024,1,1), btype="Callable")},
            {"name": "extreme_short", "bond": make_bond_row("EDGE-SHORT", 0.25, 12, date(2024,1,1), date(2024,12,31), date(2024,6,15))},
        ],
    }
    with open(DATA / "edge_cases.json", "w", encoding="utf-8") as fh:
        json.dump(edge, fh, indent=2)

    print(f"Wrote sample data to {DATA}")


if __name__ == "__main__":
    main()
