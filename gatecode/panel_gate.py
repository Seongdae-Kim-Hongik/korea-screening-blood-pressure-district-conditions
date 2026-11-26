#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Panel merge gate: run after merging and before model fitting.

Failures (stop)
  1. codes not in the 229 set, rows whose names could not be converted to codes
  2. the same (district, year) more than once
  3. the given columns (population, expected count E, outcome) present and finite in every 229 x year cell; positive columns (population, E) > 0
Warnings (do not stop; stop with --strict)
  4. suspected filling: a value equal to the column's national minimum or maximum in several consecutive years of one district / repeated across districts;
     a positive column with the same value for several consecutive years (signs of interpolation rule=2 or constant filling)
  5. year-to-year change above 1.3-fold (positive columns, relative to that year's national median ratio) - may be real population change (Sejong, new towns), so warning only;
     stricter +-10% around merger years (Cheongwon->Cheongju 2014, Yeongi->Sejong 2012, Masan/Jinhae->Changwon 2010, North/South Jeju 2006)
  6. (optional) area_col differs from the sigungu_key.csv area by more than +-5%

Command line: python3 panel_gate.py panel.csv --name-col region --cols pop,E_std,cases --positive pop,E_std --years 2011-2024
In code:      from panel_gate import panel_gate; panel_gate(df, cols=[...], positive=[...], years=range(2011,2025), name_col="region")
"""
from __future__ import annotations
import os, sys, argparse
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sigungu_key as sk


class PanelGateError(RuntimeError):
    pass


def _runs(years, flags):
    """Runs of consecutive years [(start, end, length)] (years where flags is True)."""
    out = []; cur = None
    for y, f in zip(years, flags):
        if f and cur and y == cur[1] + 1:
            cur[1] = y
        elif f:
            if cur: out.append(cur)
            cur = [y, y]
        else:
            if cur: out.append(cur); cur = None
    if cur: out.append(cur)
    return [(a, b, b - a + 1) for a, b in out]


def _fmt_years(s):
    s = sorted(set(int(y) for y in s)); rng = list(range(s[0], s[-1] + 1))
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b, _ in _runs(rng, [y in s for y in rng]))


def panel_gate(df: pd.DataFrame, cols, positive=None, years=None, code_col: str | None = None, name_col: str | None = None,
               year_col: str = "year", jump: float = 1.3, run_min: int = 2, const_run: int = 3, area_col: str | None = None, jump_cols=None, merge_jump: float = 1.1,
               strict: bool = False, label: str = "", verbose: bool = True, max_show: int = 60, raise_on_fail: bool = True):
    positive = list(positive or []); cols = list(cols)
    for c in cols + positive:
        if c not in df.columns:
            raise PanelGateError(f"[{label}] column missing: {c}")
    T = sk.load_tables(); key = T["key"]; name_of = T["name_of"]; codes229 = sorted(T["codes"])
    d = df.copy()
    fails, warns = [], []
    # 1) Codes
    if code_col is None:
        if name_col is None:
            raise PanelGateError("code_col or name_col is required")
        try:
            d = sk.attach_code(d, name_col, None)
        except sk.SigunguKeyError as e:
            raise PanelGateError(f"[{label}] FAIL: names could not be converted to codes\n{e}")
        code_col = "sigungu_cd"
    d[code_col] = d[code_col].astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.zfill(5)
    d[year_col] = pd.to_numeric(d[year_col], errors="coerce")
    if d[year_col].isna().any():
        fails.append(("year missing", d[d[year_col].isna()].head(max_show)))
    yrs = sorted(int(y) for y in (years if years is not None else d[year_col].dropna().unique()))
    d = d[d[year_col].isin(yrs)].copy(); d[year_col] = d[year_col].astype(int)
    bad = sorted(set(d[code_col]) - set(codes229))
    if bad:
        fails.append(("code not in the 229 set", pd.DataFrame({"sigungu_cd": bad})))
    # 2) Duplicates
    dup = d[d.duplicated([code_col, year_col], keep=False)]
    if len(dup):
        t = dup.groupby([code_col, year_col]).size().reset_index(name="rows")
        t["name"] = t[code_col].map(name_of)
        if name_col: t["original names"] = [", ".join(sorted(set(dup.loc[(dup[code_col] == c) & (dup[year_col] == y), name_col].astype(str)))) for c, y in zip(t[code_col], t[year_col])]
        fails.append(("duplicate (district, year)", t))
    # 3) Completeness
    grid = pd.MultiIndex.from_product([codes229, yrs], names=[code_col, year_col]).to_frame(index=False)
    dd = d.drop_duplicates([code_col, year_col])
    g = grid.merge(dd[[code_col, year_col] + list(dict.fromkeys(cols + positive + ([area_col] if area_col else [])))].assign(_row=1),
                   on=[code_col, year_col], how="left")
    miss = []
    for c in dict.fromkeys(cols + positive):
        x = pd.to_numeric(g[c], errors="coerce")
        why = np.where(g._row.isna(), "no row", np.where(x.isna(), "missing", np.where(~np.isfinite(x.fillna(0)), "non-finite",
                       np.where((c in positive) & (x <= 0), "0 or below", ""))))
        m = g.loc[why != "", [code_col, year_col]].assign(column=c, reason=why[why != ""], value=x[why != ""])
        miss.append(m)
    miss = pd.concat(miss, ignore_index=True)
    if len(miss):
        miss["name"] = miss[code_col].map(name_of)
        # Group into runs of consecutive years for readability
        summ = (miss.sort_values([code_col, "column", year_col]).groupby([code_col, "name", "column", "reason"])[year_col]
                .apply(_fmt_years)
                .reset_index().rename(columns={year_col: "year"}))
        fails.append((f"{len(miss)} missing cells (229 x {yrs[0]}-{yrs[-1]})", summ))
    # 4) Suspected filling
    fill = []
    for c in dict.fromkeys(cols + positive):
        x = pd.to_numeric(g[c], errors="coerce")
        ok = np.isfinite(x)
        if ok.sum() < 3: continue
        pos_only = c in positive
        xs = x[ok & ((x > 0) if pos_only else True)]
        if not len(xs): continue
        for tag, v in (("national minimum", xs.min()), ("national maximum", xs.max())):
            if v == 0 and not pos_only: continue
            hit = ok & np.isclose(x, v, rtol=1e-9, atol=0)
            if hit.sum() < 2: continue
            regs = g.loc[hit, code_col].unique()
            for r in regs:
                sub = g[g[code_col] == r].sort_values(year_col)
                rr = _runs(sub[year_col].tolist(), np.isclose(pd.to_numeric(sub[c], errors="coerce"), v, rtol=1e-9, atol=0).tolist())
                for a, b, n in rr:
                    if n >= run_min:
                        fill.append((r, name_of[r], c, f"same value as {tag} ({v:.6g})", f"{a}-{b}", n))
            if len(regs) >= 2:
                fill.append(("multiple", f"{len(regs)} districts", c, f"{tag} ({v:.6g}) repeated in {int(hit.sum())} cells", "", int(hit.sum())))
        if pos_only:
            for r, sub in g.sort_values(year_col).groupby(code_col):
                v = pd.to_numeric(sub[c], errors="coerce").to_numpy(); ys = sub[year_col].tolist()
                same = [False] + [bool(np.isfinite(v[i]) and np.isfinite(v[i - 1]) and np.isclose(v[i], v[i - 1], rtol=1e-12, atol=0)) for i in range(1, len(v))]
                for a, b, n in _runs(ys, same):
                    if n + 1 >= const_run:
                        fill.append((r, name_of[r], c, f"same value {v[ys.index(b)]:.6g} in consecutive years (suspected constant filling or rule=2 extrapolation)", f"{a - 1}-{b}", n + 1))
    if fill:
        warns.append(("suspected filling", pd.DataFrame(fill, columns=["sigungu_cd", "name", "column", "pattern", "year", "cells"])))
    # 5) Abrupt change: judged by the district ratio divided by that year's national median ratio (so E that follows the national rate each year flags only district-specific jumps)
    jl = []
    for c in (positive if jump_cols is None else jump_cols):
        w = g.pivot_table(index=code_col, columns=year_col, values=c, aggfunc="first").reindex(columns=yrs)
        w = w.apply(pd.to_numeric, errors="coerce")
        for y0, y1 in zip(yrs[:-1], yrs[1:]):
            if y1 != y0 + 1: continue
            a0, a1 = w[y0], w[y1]; ok = (a0 > 0) & (a1 > 0) & np.isfinite(a0) & np.isfinite(a1)
            if ok.sum() < 10: continue
            ratio = a1[ok] / a0[ok]; med = float(np.median(ratio)); rel = ratio / med
            for r in rel.index[(rel > jump) | (rel < 1 / jump)]:
                jl.append((r, name_of[r], c, f"{y0}→{y1}", a0[r], a1[r], round(float(ratio[r]), 3), round(med, 3)))
    # 5b) Merger-year break: warn when the relative ratio from the year before to the last year of a pre-merger name (Cheongwon, Yeongi, Masan, Jinhae, North/South Jeju) exceeds +-10%
    #     (earlier year too small because a pre-merger unit was left out, or inflated by adding old and new names). For cases the 1.3-fold rule misses, such as Cheongju (Cheongwon missing, -19%)
    al = T["alias"]; mg = al[(al.kind == "통합전") & (al.needs_review.astype(str) != "1") & (al.valid_to != "")]
    trans = sorted({(c, int(v[:4])) for c, v in zip(mg.sigungu_cd, mg.valid_to)})
    tl = []
    for c in (positive if jump_cols is None else jump_cols):
        w = g.pivot_table(index=code_col, columns=year_col, values=c, aggfunc="first").reindex(columns=yrs).apply(pd.to_numeric, errors="coerce")
        for code, y1 in trans:
            y0 = y1 - 1
            if y0 not in w.columns or y1 not in w.columns or code not in w.index: continue
            a0, a1 = w[y0], w[y1]; ok = (a0 > 0) & (a1 > 0)
            if ok.sum() < 10 or not ok.get(code, False): continue
            med = float(np.median(a1[ok] / a0[ok])); rel = (a1[code] / a0[code]) / med
            if rel > merge_jump or rel < 1 / merge_jump:
                tl.append((code, name_of[code], c, f"{y0}→{y1}", a0[code], a1[code], round(float(a1[code] / a0[code]), 3), round(med, 3)))
    if tl:
        warns.append((f"break around merger year (beyond +-{round((merge_jump - 1) * 100)}%; suspected missing pre-merger unit or double counting)", pd.DataFrame(tl, columns=["sigungu_cd", "name", "column", "year", "before", "after", "ratio", "national_median_ratio"])))
    if jl:
        warns.append((f"year-to-year change above {jump}-fold (relative to the national median ratio; check whether it is real)", pd.DataFrame(jl, columns=["sigungu_cd", "name", "column", "year", "before", "after", "ratio", "national_median_ratio"])))
    # 6) Area
    if area_col:
        a = g.groupby(code_col)[area_col].median()
        ref = key.set_index("sigungu_cd").area_km2.astype(float)
        rat = (pd.to_numeric(a, errors="coerce") / ref.reindex(a.index))
        off = rat[(rat - 1).abs() > 0.05]
        if len(off):
            warns.append((f"{area_col} differs from the shp geometry area by more than +-5% ({len(off)} districts)", pd.DataFrame({"sigungu_cd": off.index, "name": off.index.map(name_of),
                          area_col: a.reindex(off.index).values, "key_area_km2": ref.reindex(off.index).values, "ratio": off.round(3).values})))
    rep = dict(label=label, n_rows=len(df), years=(yrs[0], yrs[-1]), cols=cols, positive=positive, fails=fails, warns=warns,
               passed=not fails and not (strict and warns))
    if verbose:
        print(report_text(rep, max_show))
    if raise_on_fail and (fails or (strict and warns)):
        raise PanelGateError(f"[{label}] panel_gate FAIL: " + "; ".join(k for k, _ in fails + (warns if strict else [])))
    return rep


def report_text(rep, max_show=60, md=False):
    L = [f"== panel_gate [{rep['label']}] {rep['n_rows']} rows, years {rep['years'][0]}-{rep['years'][1]}, columns {rep['cols']} (positive {rep['positive']})"]
    L.append("result: " + ("PASS" if not rep["fails"] else "FAIL") + (f" - {len(rep['warns'])} warning types" if rep["warns"] else " - no warnings"))
    for tag, items in (("FAIL", rep["fails"]), ("WARN", rep["warns"])):
        for k, t in items:
            L.append(f"-- {tag}: {k} ({len(t)} lines)")
            L.append(t.head(max_show).to_markdown(index=False) if md else t.head(max_show).to_string(index=False))
            if len(t) > max_show: L.append(f"   ... {len(t) - max_show} more lines")
    return "\n".join(L)


def _main(argv):
    ap = argparse.ArgumentParser(description="panel merge gate")
    ap.add_argument("panel"); ap.add_argument("--name-col"); ap.add_argument("--code-col"); ap.add_argument("--year-col", default="year")
    ap.add_argument("--cols", required=True); ap.add_argument("--positive", default=""); ap.add_argument("--years")
    ap.add_argument("--jump", type=float, default=1.3); ap.add_argument("--area-col"); ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    d = pd.read_csv(a.panel, encoding="utf-8-sig", low_memory=False)
    yrs = None
    if a.years:
        y0, y1 = a.years.split("-"); yrs = range(int(y0), int(y1) + 1)
    try:
        panel_gate(d, cols=a.cols.split(","), positive=[x for x in a.positive.split(",") if x], years=yrs, code_col=a.code_col,
                   name_col=a.name_col, year_col=a.year_col, jump=a.jump, area_col=a.area_col, strict=a.strict, label=os.path.basename(a.panel))
    except PanelGateError as e:
        print(str(e)); return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
