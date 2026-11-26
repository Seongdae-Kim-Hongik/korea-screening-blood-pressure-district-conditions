#!/usr/bin/env python3
#  Back-calculates district examinees by sex (S_m, S_f) from E_std, offset (= S_m + S_f) and cases in 02_패널/HBP_Estd3h.csv and the 99H formula E_std = c_y * sum_s a_{s,d} * S_{s,d}
#  (a_{s,d} = sum_b age share x national rate, c_y = yearly rescaling): c_y is set each year so that sum_d S_m = national N139 male examinees, S_m is solved, and reproduction of E_std is asserted.
#  Assumption: district sum = national (N139) male examinees. The back-calculated S gives E variants (2015 fixed, 75+ +-10%), S21 and S22. Outputs in results_std3_extra only.
#  39c (75+ rates +-10%) and 39d (fixed 2015 reference rates, no yearly rescaling) were written for care-use E (national care rates), so they do not apply directly to HBP (screening N139 E) -> the same rules are applied to the 99H E formula.
#  Outputs (results_std3_extra only): E_variants_HBP.csv (year, fbd_region, E_std (reproduced), E_fixed2015, E_f75_0.9, E_f75_1.1),
#        S21_national_sexage_rates.csv (national sex x age criterion rates and age ratios), S22_table1_rates.csv (crude and age-standardised rates by period)
#  Denominator = N138 district examinees by sex (examinees of the metabolic syndrome risk factor table); national rates = N139 elevated BP / examinees by sex x age.
#  Periods: HBP (principal) 2019-2024, HBPA (auxiliary) 2013-2017, HBPF (sensitivity) 2013-2024. 2018 excluded because of the 99G_hbp criterion gate (5 million table examinees that year = 33% of those with a blood pressure measurement, female criterion rate jumps 45%).
#  Reference input = fixed analysis copy SQLite region_year (mode=ro), elevated BP count column; blank cells from the N138 district rows of the source table (mapping by 50, code join), Sejong from the province header row.
#  Outputs: 02_패널/HBP_Estd3h.csv, HBPA_Estd3h.csv, HBPF_Estd3h.csv, 04_분석/HBP/gate/ Sejong numerator-fill record
import os, sys, sqlite3, importlib.util, unicodedata
NHISL = os.environ.get("NHIS_LONG", os.path.join(os.environ.get("ST_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "02_패널", "NHIS검진_시군구_연도_long.csv"))
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); AN = os.path.join(ROOT, "04_분석"); PAN = os.path.join(ROOT, "02_패널")
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "04_분석", "HBP", "results_std3_extra", "_inputs", "nhis")
DB = os.path.expandvars("$ST_GPT_DATASET") + "/02_체육건강_시공간_GPT버전/02_체육건강_시공간_GPT버전.sqlite"
def _load(nm, f):
    s = importlib.util.spec_from_file_location(nm, os.path.join(HERE, f)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m38 = _load("m38", "38_build_Estd_all.py"); cw = _load("cw", "40_region_crosswalk.py"); m50 = _load("m50", "50_build_master_panel.py")
NFC = lambda s: unicodedata.normalize("NFC", str(s))
assert os.environ.get("ST_FBDZIP"), "set ST_FBDZIP (population folder with the corrected Changwon 2023 figure)"
YEARS = list(range(2011, 2025)); SEXES = ["남자", "여자"]
SCR = {"OTHS": ("chk__질환의심_기타질환", "N104", "기타질환", YEARS), "SUSP": ("chk__질환의심_실인원", "N104", "실인원", YEARS),
       "DXT": ("chk__유질환자_실인원", "N106", "실인원", YEARS), "TBT": ("chk__유질환자_폐결핵", "N106", "폐결핵", YEARS)}
MY = list(range(2013, 2025))
META = {"HBP": ("chk__대사_높은혈압_인원", "N139", "높은혈압", "DT_35007_N138", "높은혈압"), "HBP": ("chk__대사_높은혈압_인원", "N139", "높은혈압", "DT_35007_N138", "높은혈압"),
        "HGLU": ("chk__대사_높은혈당_인원", "N139", "높은혈당", "DT_35007_N138", "높은혈당"), "HTG": ("chk__대사_고중성지방_인원", "N139", "고중성지방혈증", "DT_35007_N138", "고중성지방혈증"),
        "LHDL": ("chk__대사_낮은HDL_인원", "N139", "낮은 HDL 콜레스테롤 혈증", "DT_35007_N138", "낮은HDL콜레스테롤혈증"), "MSPRE": ("chk__대사_주의군_인원", "N136", "주의군(1~2개)", "DT_35007_N135", "주의군(1~2개)")}
HI, CB, HT, IH = "허혈성 심장 질환 (I20-I25)", "뇌혈관 질환 (I60-I69)", "고혈압성 질환 (I10-I13)", "기타 심장 질환 (I26-I51)"
MORT = {}
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
cols = ["chk__대사_높은혈압_인원"]
RY = pd.read_sql("select year, fbd_region, " + ", ".join(f'"{c}"' for c in cols) + " from region_year where year between 2011 and 2024", con); RY["fbd_region"] = RY.fbd_region.map(NFC)
base = pd.read_sql("select year, key, fbd_region from disease_panel where tag='PERIO'", con); base["fbd_region"] = base.fbd_region.map(NFC); base["key"] = base.key.map(NFC)
PKEYS = set(base.key); assert len(base) == 3206
# -- District population by sex x age --
BANDS16 = ["0-19"] + [f"{lo}-{lo+4}" for lo in range(20, 85, 5)] + ["85+"]; BANDS18 = [f"{lo}-{lo+4}" for lo in range(0, 85, 5)] + ["85+"]
SIDO_HDR = {k for k in cw.SIDO_STD if len(k) >= 3 and (k.endswith("시") or k.endswith("도"))}
FIVE = [f"{lo}-{lo+4}세" for lo in range(0, 85, 5)]; OLD85 = ["85-89세", "90-94세", "95-99세", "100세 이상"]
EXTRA = {("충청북도", "청원군"): "충청북도|청주시"}; rows = []
for y in YEARS:
    d = pd.read_csv(os.path.join(m38.FBDZIP, f"{y}.csv"), encoding="cp949", dtype=str)
    d["행정구역별"] = d["행정구역별"].map(NFC).str.strip(); d["연령별"] = d["연령별"].map(NFC).str.strip()
    for s in SEXES: d[s] = pd.to_numeric(d[s].str.replace(",", ""), errors="coerce")
    sido = None; city = None; blocks = (d["행정구역별"] != d["행정구역별"].shift()).cumsum()
    for _, g in d.groupby(blocks, sort=False):
        nm = g["행정구역별"].iat[0]
        if nm == "전국": continue
        if nm in SIDO_HDR:
            sido = nm; city = None
            if nm != "세종특별자치시": continue
            g = g.drop_duplicates("연령별")
        sg = nm.split("-")[-1]
        if sg.endswith("시"): city = sg
        elif sg.endswith("구") and city is not None and cw.sido_std(sido) not in ("서울시", "부산시", "대구시", "인천시", "광주시", "대전시", "울산시"): continue
        else: city = None
        key = EXTRA.get((cw.sido_std(sido), sg), cw.make_key(sido, sg))
        if key not in PKEYS and key.endswith("군") and key[:-1] + "시" in PKEYS: key = key[:-1] + "시"
        for s in SEXES:
            a = g.set_index("연령별")[s]
            if pd.isna(a.get("계", np.nan)): continue
            f = a.reindex(FIVE); o = a.reindex(OLD85).fillna(0); assert f.notna().all(), (y, nm, s)
            r = {"year": y, "sex": s, "key": NFC(key), **{b: f[b + "세"] for b in BANDS18[:-1]}, "85+": o.sum()}
            r["0-19"] = f["0-4세"] + f["5-9세"] + f["10-14세"] + f["15-19세"]; r["s0-19_adult"] = f["15-19세"]; rows.append(r)
POP = pd.DataFrame(rows).groupby(["year", "key", "sex"], as_index=False).sum(numeric_only=True)
cwn = POP[(POP.key == NFC(base[base.fbd_region == NFC("경상남도창원시")].key.iat[0])) & (POP.year == 2023)][BANDS18].sum().sum()
print(f"[99H] Changwon 2023 population {cwn:,.0f} (expected 1,009,038)")
out = {}
# -- Metabolic risk factors (N138 district by sex, N139 national by sex x 16 ages) --
NATPOP16 = POP.groupby(["year", "sex"])[BANDS16].sum()
def nb_band(a):
    a = str(a).replace(" ", "")
    if a == "19세이하": return "0-19"
    if a == "85세이상": return "85+"
    if a.endswith("세") and "~" in a: lo, hi = a[:-1].split("~"); return f"{lo}-{hi}"
    return None
MY = list(range(2013, 2025))
B = pd.read_csv(os.path.join(SRC, "DT_35007_N139_national_long.csv"), encoding="utf-8-sig", dtype={"grp_code": str}); B = B[(B.item == "인원") & B.year.isin(MY) & B.sex.isin(SEXES)].copy()
B["band"] = B.age.map(nb_band); B = B[B.band.notna()]
assert B.band.nunique() == 15, B.band.unique()
EXm = B[B.grp == "수검자수"].set_index(["year", "sex", "band"]).value.unstack()[BANDS16]
NUM = B[B.grp == "높은혈압"].set_index(["year", "sex", "band"]).value.unstack()[BANDS16].fillna(0); RATE = NUM / EXm.loc[NUM.index]; UPm = EXm / NATPOP16.loc[EXm.index]

# --------- Back-calculation ---------
XD = os.path.join(AN, "HBP", "results_std3_extra")
P = pd.read_csv(os.path.join(PAN, "HBP_Estd3h.csv"), encoding="utf-8-sig"); P["fbd_region"] = P.fbd_region.map(NFC)
P = P.merge(base[["year", "fbd_region", "key"]], on=["year", "fbd_region"], how="left", validate="one_to_one"); assert P.key.notna().all()
yrs = list(range(2019, 2025)); assert set(P.year) == set(yrs)
RATE = NUM / EXm.loc[NUM.index]; UPm = EXm / NATPOP16.loc[EXm.index]
SH = {}; A = {}
for s_ in SEXES:
    X = P[["year", "key"]].merge(POP[POP.sex == s_], on=["year", "key"], how="left", validate="one_to_one"); assert X[BANDS16].notna().all().all()
    raw = X[BANDS16].values * UPm.xs(s_, level="sex").loc[X.year.values].values; SH[s_] = raw / raw.sum(1)[:, None]
    A[s_] = (SH[s_] * RATE.xs(s_, level="sex").loc[X.year.values].values).sum(1)
am, af = A["남자"], A["여자"]; Nm = EXm.xs("남자", level="sex").sum(1)
Sm = np.zeros(len(P)); cy = {}
for y in yrs:
    k = (P.year == y).values; e, o = P.E_std.values[k], P.offset.values[k]; d = am[k] - af[k]
    inv_c = (Nm.loc[y] + (af[k] * o / d).sum()) / (e / d).sum(); cy[y] = 1 / inv_c
    Sm[k] = (e * inv_c - af[k] * o) / d
P["S_m"] = Sm; P["S_f"] = P.offset - Sm
print("[recon] c_y", {y: round(v, 5) for y, v in cy.items()}, "male share range", round(float((P.S_m / P.offset).min()), 3), round(float((P.S_m / P.offset).max()), 3))
assert (P.S_m > 0).all() and (P.S_f > 0).all()
S = pd.DataFrame({"남자": P.S_m.values, "여자": P.S_f.values})
def Eraw(rate_fn):
    E = np.zeros(len(P))
    for s_ in SEXES: E += (SH[s_] * S[s_].values[:, None] * rate_fn(s_, P.year.values)).sum(1)
    return E
resc = lambda E: E * P.year.map(P.groupby("year").cases.sum()).values / pd.Series(E).groupby(P.year.values).transform("sum").values
E0 = resc(Eraw(lambda s_, yy: RATE.xs(s_, level="sex").loc[yy].values)); mx = float(np.abs(E0 / P.E_std - 1).max())
print(f"[recon] E_std reproduction max|ratio-1| = {mx:.2e}"); assert mx < 1e-8
OLD = ["75-79", "80-84", "85+"]; oi = [BANDS16.index(b) for b in OLD]
P["E_fixed2015"] = Eraw(lambda s_, yy: np.tile(RATE.xs(s_, level="sex").loc[2015].values, (len(yy), 1)))
for F in (0.9, 1.1):
    def rf(s_, yy, F=F):
        r = RATE.xs(s_, level="sex").loc[yy].values.copy(); r[:, oi] *= F; return r
    P[f"E_f75_{F}"] = resc(Eraw(rf))
for c in ("E_fixed2015", "E_f75_0.9", "E_f75_1.1"):
    print(f"[recon] {c}/E_std", (P[c] / P.E_std).describe()[["min", "50%", "max"]].round(4).to_dict(), "Σ", round(P[c].sum()), "Σcases", int(P.cases.sum()))
# Sensitivity: instead of the c_y assumption (district sum = national), perturb the male share by +-2% and see how much the E variant ratios change
for dlt in (-0.02, 0.02):
    S2 = pd.DataFrame({"남자": P.S_m.values * (1 + dlt), "여자": P.offset.values - P.S_m.values * (1 + dlt)}); Sb = S; S = S2
    r = (resc(Eraw(lambda s_, yy: RATE.xs(s_, level="sex").loc[yy].values)) / P.E_std); rf2 = Eraw(lambda s_, yy: np.tile(RATE.xs(s_, level="sex").loc[2015].values, (len(yy), 1))) / P.E_fixed2015
    print(f"[recon] male examinees perturbed {dlt:+.0%}: E_std ratio range {r.min():.4f}-{r.max():.4f}, E_fixed2015 ratio range {rf2.min():.4f}-{rf2.max():.4f}"); S = Sb
P[["year", "fbd_region", "cases", "offset", "S_m", "S_f", "E_std", "E_fixed2015", "E_f75_0.9", "E_f75_1.1"]].to_csv(os.path.join(XD, "E_variants_HBP.csv"), index=False, encoding="utf-8-sig")

# --------- S21: national sex x age criterion rates (N139, same as the E input) + age ratios ---------
rows = []
for (y, s_), r in RATE.iterrows():
    for b in BANDS16:
        rows.append(dict(year=int(y), sex=s_, age_band=b, examinees=float(EXm.loc[(y, s_), b]), hbp_cases=float(NUM.loc[(y, s_), b]), rate_per_100=100 * float(r[b])))
S21 = pd.DataFrame(rows)
refb = "40-44"; S21["ratio_vs_40_44"] = S21.rate_per_100 / S21.set_index(["year", "sex", "age_band"]).rate_per_100.xs(refb, level="age_band").reindex(pd.MultiIndex.from_arrays([S21.year, S21.sex])).values
S21["note"] = "National N139 (sex x 15 ages) criterion rate = elevated BP / examinees. District examinees and criterion counts by age are not published, so district age-specific rates cannot be made (districts have only N138 totals by sex)"
S21.to_csv(os.path.join(XD, "S21_national_sexage_rates.csv"), index=False, encoding="utf-8-sig")
# --------- S22: crude and age-standardised rates by period (direct method, standard = national examinee sex x age structure pooled over 2019-24) ---------
std = EXm.loc[EXm.index.get_level_values("year").isin(yrs)].groupby(level="sex").sum()   # Standard population by sex x age (examinees)
W = std / std.values.sum()
def per(yy):
    num = NUM.loc[NUM.index.get_level_values("year").isin(yy)].groupby(level="sex").sum(); den = EXm.loc[EXm.index.get_level_values("year").isin(yy)].groupby(level="sex").sum()
    crude = 100 * num.values.sum() / den.values.sum(); asr = 100 * float((num / den * W).values.sum())
    dist = P[P.year.isin(yy)].groupby("fbd_region")[["cases", "offset", "E_std"]].sum()
    return dict(period=f"{min(yy)}-{max(yy)}", years=len(yy), national_examinees=float(den.values.sum()), national_cases=float(num.values.sum()), crude_rate_per_100=crude, age_sex_standardised_rate_per_100=asr,
                district_crude_rate_median=float((100 * dist.cases / dist.offset).median()), district_crude_rate_p10=float((100 * dist.cases / dist.offset).quantile(.1)), district_crude_rate_p90=float((100 * dist.cases / dist.offset).quantile(.9)),
                district_ISR_median_per_100=float((100 * dist.cases / dist.E_std * (num.values.sum() / den.values.sum())).median()),
                note="National rates = N139 sex x 15 ages; ASR = direct method (standard = national examinees by sex x age pooled 2019-24); district ASR impossible because district examinees by age are not published -> indirect ISR (= SIR x national crude rate) only")
S22 = pd.DataFrame([per(yrs), per([2019, 2020, 2021]), per([2022, 2023, 2024])] + [per([y]) for y in yrs])
S22.to_csv(os.path.join(XD, "S22_table1_rates.csv"), index=False, encoding="utf-8-sig"); print(S22.drop(columns="note").round(3).to_string())
