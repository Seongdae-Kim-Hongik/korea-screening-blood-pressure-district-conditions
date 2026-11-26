#!/usr/bin/env python3
#  Changes: TAG=HBP fixed, output = 04_분석/HBP/results_std3_extra/S20_panel_extra.csv (does not overwrite results_std3),
#           road_pavement_rate(_raw) added (MASTER road pavement column, linear interpolation within district then 1 SD z; needed by the negctl_road specification in 88k conf)
#  Reason: without results_std3/S20_panel_extra.csv, DD lacks columns such as urban_q5 and road_pavement_rate -> DD$urban_q5 is NULL -> factor(NULL)=integer(0) assignment error
import os, unicodedata
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
NFC = lambda s: unicodedata.normalize("NFC", str(s))
VER = os.environ.get("ST_VER", "std3").strip() or "std3"; TAG = "HBP"
OUTD = os.path.join(ROOT, "04_분석", TAG); RES = os.path.join(OUTD, f"results_{VER}_extra"); os.makedirs(RES, exist_ok=True)
P = pd.read_csv(os.path.join(OUTD, f"panel_{TAG}_{VER}.csv"), encoding="utf-8-sig"); P["fbd_region"] = P.fbd_region.map(NFC)
ROAD = [c for c in pd.read_parquet(os.path.join(ROOT, "02_패널", "MASTER_시군구_연도_wide.parquet"), columns=None).columns if c.startswith("eloc__DT_1YL20721__도로포장률")][0]
M = pd.read_parquet(os.path.join(ROOT, "02_패널", "MASTER_시군구_연도_wide.parquet"),
                    columns=["year", "fbd_region", "population", "boundary_flag", "nhis__관내전체__진료실인원수", "nhis__관외전체__진료실인원수", "chk__요양기관_의원", ROAD])
M["fbd_region"] = M.fbd_region.map(NFC)
X = P[["year", "fbd_region", "population", "urban_population_share_raw"]].merge(M.drop(columns="population"), on=["year", "fbd_region"], how="left", validate="one_to_one")
assert len(X) == len(P)
X["outside_care_share_raw"] = 100 * X["nhis__관외전체__진료실인원수"] / (X["nhis__관내전체__진료실인원수"] + X["nhis__관외전체__진료실인원수"])
X["clinics_per_100k_raw"] = X["chk__요양기관_의원"] / X["population"] * 1e5
X["road_pavement_rate_raw"] = pd.to_numeric(X[ROAD], errors="coerce")
nimp = {}
for c in ("outside_care_share_raw", "clinics_per_100k_raw", "road_pavement_rate_raw"):
    nimp[c] = int(X[c].isna().sum())
    X = X.sort_values(["fbd_region", "year"])
    X[c] = X.groupby("fbd_region")[c].transform(lambda s: s.interpolate(limit_direction="both"))
    if X[c].isna().any():   # District missing in all years -> yearly mean
        nimp[c + "_yearmean"] = int(X[c].isna().sum()); X[c] = X[c].fillna(X.groupby("year")[c].transform("mean"))
    assert X[c].notna().all(), c
    X[c.replace("_raw", "")] = (X[c] - X[c].mean()) / X[c].std()
X["urban_q5"] = pd.qcut(X.urban_population_share_raw.rank(method="first"), 5, labels=False) + 1
X["urban_rw2_bin"] = pd.qcut(X.urban_population_share_raw.rank(method="first"), 20, labels=False) + 1
BCH = {"세종시세종시", "대구시군위군", "충청북도청주시", "경상남도창원시"}
fl = X.boundary_flag.fillna("").astype(str)
X["boundary_change"] = X.fbd_region.isin(BCH).astype(int)
anyr = set(X.fbd_region[fl.str.len() > 0]) | BCH
X["boundary_any"] = X.fbd_region.isin(anyr).astype(int)
out = X[["year", "fbd_region", "outside_care_share_raw", "outside_care_share", "clinics_per_100k_raw", "clinics_per_100k", "road_pavement_rate_raw", "road_pavement_rate",
         "urban_q5", "urban_rw2_bin", "boundary_change", "boundary_any"]].sort_values(["year", "fbd_region"])
out.to_csv(os.path.join(RES, "S20_panel_extra.csv"), index=False, encoding="utf-8-sig")
print(f"[88a_hbpx] {RES}/S20_panel_extra.csv {len(out)} rows; road col {ROAD}; imputed cells {nimp}")
print(out[["outside_care_share_raw", "clinics_per_100k_raw", "road_pavement_rate_raw"]].describe().round(2).T)
print("Spearman outside vs urban:", round(X.outside_care_share_raw.corr(X.urban_population_share_raw, method="spearman"), 3),
      "clinics vs urban:", round(X.clinics_per_100k_raw.corr(X.urban_population_share_raw, method="spearman"), 3),
      "road vs urban:", round(X.road_pavement_rate_raw.corr(X.urban_population_share_raw, method="spearman"), 3))
