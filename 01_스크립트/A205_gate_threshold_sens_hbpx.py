#!/usr/bin/env python3
#         'Two-year k-fold departure and return' = two consecutive years >=k-fold or <=1/k-fold in the same direction relative to both the previous year and the return year. Original rule k=3 -> compared with k=2 and 4.
#  Outputs: results_std3_extra/A205_gate_threshold_sens.csv, A205_flagged_cells.csv
import os, numpy as np, pandas as pd
W = os.environ.get("ST_WORK", os.getcwd()); R = os.environ.get("ST_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); R0 = os.environ["ST_ROOT_ORIG"]; XD = f"{R}/04_분석/HBP/results_std3_extra"
T7 = pd.read_csv(f"{W}/panel_correction/src/T07_마을체육시설_정정기록.csv", encoding="utf-8-sig", dtype={"sigungu_cd": str})
T7b = pd.read_csv(f"{W}/panel_correction/src/village_facility_counts_corrected.csv", encoding="utf-8-sig", dtype={"sigungu_cd": str})
s6 = T7[T7.step.str.startswith("S6")]; dev6 = s6[s6.evidence.str.contains("3배")]
B = T7b.copy(); B["x"] = B.vil_n_corrected
k6 = B.set_index(["sigungu_cd", "year"]).index.isin(list(zip(s6.sigungu_cd, s6.year)))
B.loc[k6, "x"] = B.loc[k6, "vil_n_sqlite"]
def flag_dev(g, k):
    x = g.sort_values("year").set_index("year").x; yrs = list(x.index); out = []
    for i in range(1, len(yrs) - 1):
        a, v, b = x.iloc[i - 1], x.iloc[i], x.iloc[i + 1]
        if min(a, v, b) > 0 and ((v / a >= k and v / b >= k) or (v / a <= 1 / k and v / b <= 1 / k)): out.append((yrs[i], "single_year"))
    for i in range(1, len(yrs) - 2):
        a, v1, v2, c = x.iloc[i - 1], x.iloc[i], x.iloc[i + 1], x.iloc[i + 2]
        if min(a, v1, v2, c) > 0:
            up = all(v / r >= k for v in (v1, v2) for r in (a, c)); dn = all(v / r <= 1 / k for v in (v1, v2) for r in (a, c))
            if up or dn: out += [(yrs[i], "two_year"), (yrs[i + 1], "two_year")]
    return out
rows, cells = [], []
for k in (2, 3, 4):
    fl = []
    for cd, g in B.dropna(subset=["x"]).groupby("sigungu_cd"):
        for y, kind in flag_dev(g, k): fl.append((cd, int(y), kind))
    fl = sorted(set(fl)); ref = set(zip(dev6.sigungu_cd, dev6.year.astype(int)))
    got = set((a, b) for a, b, _ in fl)
    rows.append(dict(rule="(1) village sports facilities k-fold departure (S6)", threshold=f"k={k}", original=(k == 3), n_cells_all_years=len(got), n_cells_2019_24=sum(1 for _, y in got if 2019 <= y <= 2024),
                     n_regions=len(set(a for a, _ in got)), overlap_with_original_S6_dev=len(got & ref), original_S6_dev_cells=len(ref)))
    cells += [dict(rule="village", threshold=k, sigungu_cd=a, year=b, kind=c) for a, b, c in fl]
V1 = pd.read_csv(f"{R0}/02_패널/EXT_canonical_pool_HBP_261118.csv", encoding="utf-8-sig", dtype={"sigungu_cd": str})
C = pd.read_csv(f"{W}/panel_correction/out/EXT_canonical_pool_HBP_corrected.csv", encoding="utf-8-sig", dtype={"sigungu_cd": str})
CAN = os.path.expandvars("$ST_GPT_DATASET") + "/00_재구축_원자료_GPT버전/원본수집_GPT버전/R_Studio/FBD_DATA_ZIP/통합자료_261030/01_공변량_229x2011_2024.csv"
CC = pd.read_csv(CAN, encoding="utf-8-sig", dtype={"sigungu_cd": str})
bl = CC.pivot(index="sigungu_cd", columns="year", values="basic_livelihood_recipient_rate")
cdmap = V1.drop_duplicates("sigungu_cd").set_index("sigungu_cd").fbd_region
ref_m = bl[[2020, 2024]].mean(1)
blv2 = C.pivot(index="sigungu_cd", columns="year", values="basic_livelihood_rate").reindex(bl.index)
for p in (0.10, 0.20, 0.33, 0.50):
    f = pd.concat([(bl[y] < p * ref_m).rename(y) for y in (2021, 2022, 2023)], axis=1)
    idx = [(r, y) for y in f.columns for r in f.index[f[y]]]
    rows.append(dict(rule="(2) public assistance 2021-23 < p x (2020 and 2024 mean)", threshold=f"p={p:.0%}", original=(p == 0.20), n_cells_all_years=len(idx), n_cells_2019_24=len(idx), n_regions=len(set(r for r, _ in idx)),
                     overlap_with_original_S6_dev=np.nan, original_S6_dev_cells=np.nan,
                     note=f"cells with |change|>0.005 in 2021-23, corrected (observations restored) vs before correction = {int(((blv2[[2021,2022,2023]] - bl[[2021,2022,2023]]).abs() > 0.005).values.sum())}; districts flagged: " + ",".join(sorted(set(str(cdmap.get(r, r)) for r, _ in idx)))))
    cells += [dict(rule="basic_livelihood", threshold=p, sigungu_cd=r, year=y, kind="collapse") for r, y in idx]
P = pd.read_csv(f"{R}/04_분석/HBP/panel_HBP_std3.csv", encoding="utf-8-sig").sort_values(["fbd_region", "year"])
MV = ["ext__walking_rate", "moderate_pa_rate", "ext__public_sport_fac_per100k", "ext__village_sport_fac_per100k", "obesity_rate", "ext__high_risk_drinking", "ext__smoking_rate", "ext__screening_uptake",
      "im_specialists_per_100k", "basic_livelihood_rate", "urban_population_share", "physicians_per_1000", "sex_ratio", "fiscal_independence", "pop80_share"]
for k in (2, 3, 4, 5):
    tot = 0; per = {}
    for v in MV:
        x = P[v + "_raw"]; g = P.groupby("fbd_region")[v + "_raw"]
        nbm = (g.shift(1) + g.shift(-1)) / 2; nbm = nbm.fillna(g.shift(1)).fillna(g.shift(-1))
        r = x / nbm; m = ((r < 1 / k) | (r > k)) & (nbm > 0); per[v] = int(m.sum()); tot += per[v]
        cells += [dict(rule="gate_" + v, threshold=k, sigungu_cd=a, year=int(b), kind="vs neighbour mean") for a, b in P.loc[m, ["fbd_region", "year"]].values]
    rows.append(dict(rule="(3) gate below 1/k or above k times the neighbouring-year mean (corrected panel, 15 variables)", threshold=f"k={k}", original=(k == 5), n_cells_all_years=tot, n_cells_2019_24=tot, n_regions=np.nan,
                     overlap_with_original_S6_dev=np.nan, original_S6_dev_cells=np.nan, note="; ".join(f"{a}={b}" for a, b in per.items() if b)))
R = pd.DataFrame(rows); R.to_csv(f"{XD}/A205_gate_threshold_sens.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(cells).to_csv(f"{XD}/A205_flagged_cells.csv", index=False, encoding="utf-8-sig"); print(R.to_string())
