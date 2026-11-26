#!/usr/bin/env python3
"""Pre-analysis data gate: checks the covariates of a district-year panel before they enter a model.
Usage: python3 data_gate.py <panel.csv> [--year year] [--region region]
Checks: (1) all districts 0/missing/constant in a given year  (2) the same districts 0 every year (structural zeros by district)
      (3) columns whose variance is explained by year alone (R^2>=0.8)  (4) abrupt change in the yearly mean (2-fold or more)  (5) ratio columns above 100
"""
import sys, argparse, numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("panel"); ap.add_argument("--year", default="year"); ap.add_argument("--region", default="region")
a = ap.parse_args()
try: d = pd.read_csv(a.panel, low_memory=False, encoding="utf-8-sig")
except UnicodeDecodeError: d = pd.read_csv(a.panel, low_memory=False, encoding="cp949")
Y, R = a.year, a.region
d[Y] = pd.to_numeric(d[Y], errors="coerce"); yrs = sorted(d[Y].dropna().unique()); flags = []
for c in d.columns:
    if c in (Y, R): continue
    x = pd.to_numeric(d[c], errors="coerce")
    if x.notna().sum() < 30 or x.nunique(dropna=True) < 2: continue
    g = pd.DataFrame({"y": d[Y], "r": d[R] if R in d else 0, "x": x})
    by = g.groupby("y")["x"]
    zero = [int(y) for y, s in by if (s.fillna(0) == 0).mean() >= 0.98]
    const = [int(y) for y, s in by if s.nunique(dropna=True) <= 1 and int(y) not in zero]
    if zero: flags.append((c, "all 0/missing in a year", zero))
    if const: flags.append((c, "constant in a year", const))
    if R in d:
        zr = g.assign(z=(g.x.fillna(0) == 0)).groupby("r")["z"].mean()
        n = int((zr == 1).sum())
        if 0 < n < zr.size * 0.6 and n >= 5 and not zero: flags.append((c, "districts 0 in every year", f"{n} districts"))
    m = by.mean(); tot = ((x - x.mean()) ** 2).sum()
    if tot > 0:
        r2 = float(((g["y"].map(m) - x.mean()) ** 2).sum() / tot)
        if r2 >= 0.8: flags.append((c, "year explains most of the variance", f"R2={r2:.2f}"))
    mm = m[m > 0]
    if len(mm) >= 2 and (mm.max() / mm.min()) >= 2: flags.append((c, "yearly means differ 2-fold or more", f"{mm.idxmin():.0f}:{mm.min():.3g} vs {mm.idxmax():.0f}:{mm.max():.3g}"))
    if any(k in c for k in ("율", "률", "rate", "pct", "ratio", "%")) and x.max() > 100: flags.append((c, "ratio column above 100", f"max={x.max():.1f}"))
print(f"panel {len(d):,} rows, years {yrs[0]:.0f}-{yrs[-1]:.0f}, columns checked {d.shape[1]}")
if not flags: print("PASS: no warnings")
else:
    print(f"{len(flags)} warnings - check the source data before model fitting")
    for c, k, v in flags: print(f"  [{k}] {c}: {v}")
    sys.exit(1)
