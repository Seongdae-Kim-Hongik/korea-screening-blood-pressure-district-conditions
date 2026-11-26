#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared tool for joining on district codes.

Never join on names: convert to sigungu_cd (5 digits, 229 scheme) first, then join.
  to_code(names, year=None)              name (any spelling) -> sigungu_cd. Stops with an exception when not found (no silent NA).
  attach_code(df, name_col, year_col)    adds a sigungu_cd column to a data frame. Stops on failure.
  read_shp_checked(path)                 reads final.shp, re-attaches canonical_region by code and asserts code, name and area (+-5%).
  name_kind(names)                       reports the kind of spelling (district / general district / pre-merger / province / national / unknown).
  explicit_fill(df, ...)                 explicit filling, only when filling missing values is unavoidable (filled cells are logged).

Tables: sigungu_key.csv (229 codes) and sigungu_alias.csv (aliases) in the same folder.
Command line: python3 sigungu_key.py "<province> <district>" [--year 2020]
              python3 sigungu_key.py --file panel.csv --col region [--year-col year]
"""
from __future__ import annotations
import os, re, sys, unicodedata, warnings
from collections import defaultdict
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_CSV = os.path.join(HERE, "sigungu_key.csv")
ALIAS_CSV = os.path.join(HERE, "sigungu_alias.csv")
DEFAULT_SHP = os.path.expandvars("$ST_DATA_ROOT") + "/기타/R_Studio/FBD_DATA_ZIP/final.shp"

# Province spellings -> short names. Longest spellings are matched first. Same table as the R version (sigungu_key.R).
SIDO_FORMS = {
    "서울": ["서울특별시", "서울시", "서울"], "부산": ["부산광역시", "부산시", "부산"],
    "대구": ["대구광역시", "대구시", "대구"], "인천": ["인천광역시", "인천시", "인천"],
    "광주": ["광주광역시", "광주시", "광주"], "대전": ["대전광역시", "대전시", "대전"],
    "울산": ["울산광역시", "울산시", "울산"], "세종": ["세종특별자치시", "세종시", "세종"],
    "경기": ["경기도", "경기"], "강원": ["강원특별자치도", "강원도", "강원"],
    "충북": ["충청북도", "충북"], "충남": ["충청남도", "충남"],
    "전북": ["전북특별자치도", "전라북도", "전북"], "전남": ["전라남도", "전남"],
    "경북": ["경상북도", "경북"], "경남": ["경상남도", "경남"],
    "제주": ["제주특별자치도", "제주도", "제주"],
}
_FORMS = sorted([(f, s) for s, fs in SIDO_FORMS.items() for f in fs], key=lambda x: -len(x[0]))
NATIONAL = {"전국", "합계", "계", "총계", "전체", "소계", "national", "total"}


class SigunguKeyError(ValueError):
    """Raised when a district name cannot be converted to a code or a table/map assertion fails."""


def norm(x) -> str:
    """NFC, remove numeric codes in parentheses, remove spaces, '-' and '_'."""
    if x is None or (isinstance(x, float) and x != x):
        return ""
    s = unicodedata.normalize("NFC", str(x))
    s = re.sub(r"\(\s*\d+\s*\)", "", s)
    s = re.sub(r"[\s　\-_]", "", s)
    return s


def split_sido(n: str):
    """Normalised string -> [(province short name, remainder)] candidates. When the province is written twice, the stripped candidate is also returned.
    Both stripped and unstripped candidates are returned, so a name that repeats the province still matches."""
    out = []
    for f, s in _FORMS:
        if n.startswith(f) and len(n) > len(f):
            rest = n[len(f):]
            out.append((s, rest))
            changed = True
            while changed:
                changed = False
                for f2 in SIDO_FORMS[s]:
                    if rest.startswith(f2) and len(rest) > len(f2):
                        rest = rest[len(f2):]; out.append((s, rest)); changed = True; break
    return out


def _strip_suffix(r: str) -> str:
    return re.sub(r"(시|군|구)$", "", r)


_CACHE = {}


def _num(v):
    v = pd.to_numeric(v, errors="coerce")
    return None if pd.isna(v) else int(v)


def _yr(d):
    d = "" if d is None or (isinstance(d, float) and d != d) else str(d).strip()
    return int(d[:4]) if re.match(r"^\d{4}", d) else None


def load_tables(key_csv: str = KEY_CSV, alias_csv: str = ALIAS_CSV):
    k = (key_csv, alias_csv)
    if k in _CACHE:
        return _CACHE[k]
    key = pd.read_csv(key_csv, dtype=str, encoding="utf-8-sig")
    al = pd.read_csv(alias_csv, dtype=str, encoding="utf-8-sig").fillna("")
    assert len(key) == 229 and key.sigungu_cd.is_unique, "sigungu_key.csv must have 229 unique codes"
    codes = set(key.sigungu_cd)
    bad = set(al.loc[(al.needs_review != "1") & (al.sigungu_cd != ""), "sigungu_cd"]) - codes
    assert not bad, f"codes in the alias table not in the 229 set: {bad}"
    exact = defaultdict(list); pair = defaultdict(list); bare = defaultdict(list); short = defaultdict(list); review = {}
    for i, r in al.iterrows():
        n = norm(r.alias)
        if r.needs_review == "1":
            review[n] = r.source_note; continue
        row = (r.sigungu_cd, r.kind, _yr(r.valid_from), _yr(r.valid_to), r.alias)
        exact[n].append(row)
        sp, gp = r.sido_part, norm(r.sigungu_part)
        if gp:
            if sp:
                pair[(sp, gp)].append(row)
                short[(sp, _strip_suffix(gp))].append(row)
            bare[gp].append(row)
    T = dict(key=key, alias=al, codes=codes, exact=exact, pair=pair, bare=bare, short=short, review=review,
             name_of=dict(zip(key.sigungu_cd, key.canonical_region)))
    _CACHE[k] = T
    return T


def _resolve(name, T, sido_hint=None):
    """One name -> (rows, method, message). Empty rows means failure."""
    n = norm(name)
    if not n:
        return [], "빈값", "empty name"
    if sido_hint is not None:               # When the province is known separately (e.g. checking shp sigungu_nm): only the (province, name) pair is used
        cands = [(sido_hint, n)] + [c for c in split_sido(n) if c[0] == sido_hint]
        rows = [x for s_, r in cands for x in T["pair"].get((s_, r), [])]
        return (rows, "시도힌트", "") if rows else ([], "없음", f"{sido_hint}|{n} pair not in the alias table")
    if n in T["review"]:
        return [], "검토필요", "alias needs review: " + T["review"][n]
    if n in T["exact"]:
        return T["exact"][n], "정확", ""
    if n in {f for f, _ in _FORMS}:
        return [], "시도", "province name (looks like a province total row)" + (". If this is a district sharing its name with others, prefix the province name" if n == "광주시" else "")
    if n.lower() in NATIONAL:
        return [], "전국", "national/total row"
    cands = split_sido(n)
    if any(r in SIDO_FORMS[sd] for sd, r in cands):
        return [], "시도", "province total row with the province name written twice"
    rows = []
    for s, r in cands:                       # 1) Full province + district name
        rows += T["pair"].get((s, r), [])
    if rows:
        return rows, "시도+시군구", ""
    for s, r in cands:                       # 2) Province + district with the trailing si/gun/gu dropped (food-safety style)
        rows += T["short"].get((s, r), [])
        if not rows and _strip_suffix(r):
            rows += T["short"].get((s, _strip_suffix(r)), [])
    if rows:
        return rows, "province + district (si/gun/gu dropped)", ""
    if n in T["bare"]:  # 3) District name without province (fails as ambiguous when the same name exists in several provinces)
        return T["bare"][n], "시군구만", ""
    if cands:
        return [], "없음", f"province-district pair not in the alias table: {[f'{s}|{r}' for s, r in cands]}"
    return [], "없음", "not in the alias table"


def _pick(rows, year, subdistrict):
    codes = sorted({r[0] for r in rows})
    if len(codes) > 1:
        return None, "ambiguous: " + ", ".join(codes)
    kinds = {r[1] for r in rows}
    if kinds == {"일반구"} and subdistrict != "city":
        return None, f"general district or sub-area spelling (part of city {codes[0]}). Blocked because it could be double counted with the city total row - if intended, use subdistrict='city'"
    msg = ""
    if year is not None and not (isinstance(year, float) and year != year):
        y = int(year)
        ok = any((r[2] is None or y >= r[2]) and (r[3] is None or y <= r[3]) for r in rows)
        if not ok:
            msg = "period mismatch: " + "; ".join(f"{r[4]}({r[2] or ''}~{r[3] or ''})" for r in rows)
    return codes[0], msg


def to_code(names, year=None, subdistrict: str = "error", strict_period: bool = False,
            key_csv: str = KEY_CSV, alias_csv: str = ALIAS_CSV, _detail: bool = False):
    """Name(s) -> list of sigungu_cd (5-character strings). SigunguKeyError if any is not found.

    year: scalar or the same length as names. Warning when outside an alias's valid period (exception with strict_period=True).
    subdistrict: 'error' (default; blocks general district, branch office and health-centre area spellings) | 'city' (attach the parent city code; sum yourself).
    """
    T = load_tables(key_csv, alias_csv)
    scalar = isinstance(names, (str, bytes)) or not hasattr(names, "__iter__")
    names = [names] if scalar else list(names)
    years = [year] * len(names) if (year is None or not hasattr(year, "__iter__") or isinstance(year, str)) else list(year)
    if len(years) != len(names):
        raise ValueError("year length differs from names")
    memo = {}; out = []; fails = defaultdict(set); period = defaultdict(set); detail = []
    for nm, y in zip(names, years):
        k = (nm, y)
        if k not in memo:
            rows, how, m = _resolve(nm, T)
            if rows:
                c, m2 = _pick(rows, y, subdistrict)
                memo[k] = (c, how, m2 if c else m2)
            else:
                memo[k] = (None, how, m)
        c, how, m = memo[k]
        out.append(c); detail.append((nm, y, c, how, m))
        if c is None:
            fails[(str(nm), m)].add(y)
        elif m.startswith("시기불일치"):
            period[(str(nm), m)].add(y)
    if fails:
        lines = [f"  - '{n}' : {m}" + (f" (years {sorted(v for v in ys if v is not None)[:6]})" if any(v is not None for v in ys) else "")
                 for (n, m), ys in sorted(fails.items())]
        raise SigunguKeyError(f"district coding failed for {len(fails)} names - join stopped (no silent NA).\n" + "\n".join(lines[:200]) +
                              "\nIf an alias is correct, add one line to sigungu_alias.csv (with its source) and run again.")
    if period:
        msg = "years outside the alias validity period (attached with the same code; check whether the source uses retrospective spelling):\n" + "\n".join(
            f"  - '{n}' years {sorted(ys)[:8]} : {m}" for (n, m), ys in sorted(period.items()))
        if strict_period:
            raise SigunguKeyError(msg)
        warnings.warn(msg, stacklevel=2)
    if _detail:
        return detail
    return out[0] if scalar else out


def name_kind(names, key_csv: str = KEY_CSV, alias_csv: str = ALIAS_CSV):
    """Kind of each name: district / general district (sub-area) / pre-merger / province / national / ambiguous / unknown / needs review."""
    T = load_tables(key_csv, alias_csv); out = []
    for nm in (names if hasattr(names, "__iter__") and not isinstance(names, str) else [names]):
        rows, how, m = _resolve(nm, T)
        if not rows:
            out.append({"시도": "시도", "전국": "전국", "검토필요": "검토필요"}.get(how, "미확인")); continue
        codes = {r[0] for r in rows}; kinds = {r[1] for r in rows}
        out.append("모호" if len(codes) > 1 else ("일반구" if kinds == {"일반구"} else ("통합전" if kinds <= {"통합전"} else "시군구")))
    return out


def attach_code(df: pd.DataFrame, name_col: str, year_col: str | None = None, out_col: str = "sigungu_cd",
                subdistrict: str = "error", drop_kinds=None, strict_period: bool = False, **kw) -> pd.DataFrame:
    """Return a new df with a sigungu_cd column. Stops if any name fails.

    drop_kinds: list of row kinds to drop beforehand (e.g. the province and national kinds). The number of dropped rows is printed (never dropped silently).
    Pre-merger units (Masan, Jinhae, Cheongwon, Yeongi, etc.) attached to the same code can create (code, year) duplicates, so sum them yourself and check with panel_gate.
    """
    d = df.copy()
    if drop_kinds:
        k = pd.Series(name_kind(d[name_col].tolist(), **kw), index=d.index)
        drop = k.isin(drop_kinds)
        if drop.any():
            print(f"[attach_code] {name_col}: {drop.sum()} rows dropped (kinds {sorted(k[drop].unique())}), e.g. {d.loc[drop, name_col].drop_duplicates().head(5).tolist()}")
        d = d[~drop].copy()
    yrs = d[year_col].tolist() if year_col else None
    d[out_col] = to_code(d[name_col].tolist(), year=yrs, subdistrict=subdistrict, strict_period=strict_period, **kw)
    det = to_code(d[name_col].drop_duplicates().tolist(), subdistrict=subdistrict, _detail=True, **kw)
    T = load_tables(**kw)
    merged = [(n, c) for n, y, c, h, m in det if any(r[1] == "통합전" for r in _resolve(n, T)[0])]
    if merged:
        print(f"[attach_code] {len(merged)} pre-merger unit spellings attached to merged codes - sum by (code, year): {merged[:8]}")
    return d


def explicit_fill(df: pd.DataFrame, col: str, how: str, reason: str, code_col: str = "sigungu_cd", year_col: str = "year",
                  log_path: str | None = None) -> pd.DataFrame:
    """Only when filling is unavoidable. how='zero' (structural zeros for counts) | 'interp' (linear interpolation within the same district; nearest value at the ends).
    Filling with "other districts' values" such as the national minimum or mean is not offered. Filled cells are printed and appended to a CSV when log_path is given."""
    if not reason:
        raise ValueError("reason (why the cells are filled) is required")
    d = df.sort_values([code_col, year_col]).copy()
    miss = d[col].isna()
    if how == "zero":
        d.loc[miss, col] = 0
    elif how == "interp":
        d[col] = d.groupby(code_col)[col].transform(lambda s: s.interpolate(limit_direction="both"))
    else:
        raise ValueError("how must be 'zero' or 'interp'")
    filled = d.loc[miss, [code_col, year_col, col]].assign(column=col, how=how, reason=reason)
    print(f"[explicit_fill] {col}: {len(filled)} cells filled ({how}) - {reason}")
    if len(filled):
        print(filled.head(30).to_string(index=False))
    if log_path and len(filled):
        filled.to_csv(log_path, mode="a", header=not os.path.exists(log_path), index=False, encoding="utf-8-sig")
    still = d[col].isna().sum()
    if still:
        raise SigunguKeyError(f"{col}: {still} cells still missing after filling (whole district empty). Check the source data")
    return d


def read_shp_checked(path: str = DEFAULT_SHP, crs: int = 5179, area_tol: float = 0.05, key_csv: str = KEY_CSV,
                     alias_csv: str = ALIAS_CSV):
    """Read final.shp, re-attach canonical_region by sigungu_cd and assert.
    Assertions: 229 rows, codes unique and equal to the 229 set, sigungu_nm matches the code's name, geometry area within +-5% of the key area.
    The shp region labels are not trusted (differences are reported as warnings and replaced by code-based values; originals kept in region_shp)."""
    import geopandas as gpd
    T = load_tables(key_csv, alias_csv); key = T["key"]
    g = gpd.read_file(path)
    if g.crs is None:
        g = g.set_crs(crs)
    elif g.crs.to_epsg() != crs:
        g = g.to_crs(crs)
    errs = []
    if "sigungu_cd" not in g.columns:
        raise SigunguKeyError("shp has no sigungu_cd column")
    g["sigungu_cd"] = g["sigungu_cd"].astype(str).str.strip().str.zfill(5)
    if len(g) != 229: errs.append(f"row count {len(g)} != 229")
    dup = g.sigungu_cd[g.sigungu_cd.duplicated()].tolist()
    if dup: errs.append(f"duplicate codes {dup}")
    extra = sorted(set(g.sigungu_cd) - T["codes"]); missing = sorted(T["codes"] - set(g.sigungu_cd))
    if extra: errs.append(f"codes not in the 229 set {extra}")
    if missing: errs.append(f"missing codes {missing}")
    k = key.set_index("sigungu_cd")
    if "sigungu_nm" in g.columns:
        for c, nm in zip(g.sigungu_cd, g.sigungu_nm):
            if c not in k.index: continue
            rows, _, _ = _resolve(nm, T, sido_hint=k.at[c, "sido"])
            if c not in {r[0] for r in rows}:
                rows2, _, _ = _resolve(nm, T)
                if c not in {r[0] for r in rows2}:
                    errs.append(f"name mismatch {c}: shp '{nm}' vs key '{k.at[c, 'canonical_region']}'")
    a = g.geometry.area / 1e6
    for c, ai in zip(g.sigungu_cd, a):
        if c in k.index:
            ref = float(k.at[c, "area_km2"])
            if abs(ai / ref - 1) > area_tol:
                errs.append(f"area mismatch {c} {k.at[c, 'canonical_region']}: shp {ai:.1f} vs key {ref:.1f} km2")
    if errs:
        raise SigunguKeyError("read_shp_checked FAIL:\n  " + "\n  ".join(errs[:60]))
    g["canonical_region"] = g.sigungu_cd.map(k["canonical_region"])
    if "region" in g.columns:
        lab = g["region"].astype(str).map(norm)
        bad = g.loc[lab != g.canonical_region, ["sigungu_cd", "region", "canonical_region"]]
        if len(bad):
            warnings.warn("rows whose shp region label differs from the code (corrected by code):\n" + bad.to_string(index=False), stacklevel=2)
        g = g.rename(columns={"region": "region_shp"})
    g["region"] = g["canonical_region"]
    g["area_km2"] = a.values
    return g


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="district name -> sigungu_cd")
    ap.add_argument("names", nargs="*"); ap.add_argument("--year", type=int)
    ap.add_argument("--file"); ap.add_argument("--col", default="region"); ap.add_argument("--year-col")
    ap.add_argument("--subdistrict", default="error")
    a = ap.parse_args(argv)
    try:
        if a.file:
            d = pd.read_csv(a.file, dtype=str, encoding="utf-8-sig")
            d = attach_code(d, a.col, a.year_col, subdistrict=a.subdistrict)
            print(f"PASS: {a.file} {a.col} {d[a.col].nunique()} names -> {d.sigungu_cd.nunique()} codes")
        else:
            for n, y, c, h, m in to_code(a.names, year=a.year, subdistrict=a.subdistrict, _detail=True):
                print(f"{n}\t{c}\t{load_tables()['name_of'][c]}\t{h}\t{m}")
    except SigunguKeyError as e:
        print(str(e)); return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
