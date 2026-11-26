#!/usr/bin/env python3
#  Outputs: 04_분석/HBP/results_std3_extra/panel_HBP_vonly.csv (village sports facility correction only), panel_HBP_blonly.csv (public assistance correction only), B279_panel_diff.csv
import os, numpy as np, pandas as pd
R = os.environ.get("ST_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); R0 = os.environ["ST_ROOT_ORIG"]; XD = f"{R}/04_분석/HBP/results_std3_extra"
rd = lambda p: pd.read_csv(p, encoding="utf-8-sig").sort_values(["year", "fbd_region"]).reset_index(drop=True)
V1 = rd(f"{R0}/04_분석/HBP/panel_HBP_std3.csv"); V2 = rd(f"{R}/04_분석/HBP/panel_HBP_std3.csv")
assert (V1.fbd_region == V2.fbd_region).all() and (V1.year == V2.year).all()
VIL, BL = "ext__village_sport_fac_per100k", "basic_livelihood_rate"
z = lambda r: (r - r.mean()) / r.std(ddof=0)
for c in (VIL, BL):
    assert np.allclose(z(V2[c + "_raw"]), V2[c], atol=1e-10), c; assert np.allclose(z(V1[c + "_raw"]), V1[c], atol=1e-10), c
def swap(base, src, col):
    d = base.copy(); d[col + "_raw"] = src[col + "_raw"].values; d[col] = z(d[col + "_raw"]); return d
back = swap(swap(V2, V1, VIL), V1, BL)
num = [c for c in V1.columns if V1[c].dtype != object]
assert all(np.allclose(back[c], V1[c], atol=1e-10, equal_nan=True) for c in num), "reverting both corrections does not reproduce the original panel"
vonly = swap(V2, V1, BL)
blonly = swap(V2, V1, VIL)
vonly.to_csv(f"{XD}/panel_HBP_vonly.csv", index=False, encoding="utf-8-sig"); blonly.to_csv(f"{XD}/panel_HBP_blonly.csv", index=False, encoding="utf-8-sig")
rows = []
for nm, d in (("orig", V1), ("corr", V2), ("vonly", vonly), ("blonly", blonly)):
    rows.append(dict(panel=nm, village_cells_diff_vs_orig=int((d[VIL + "_raw"] - V1[VIL + "_raw"]).abs().gt(1e-9).sum()), bl_cells_diff_vs_orig=int((d[BL + "_raw"] - V1[BL + "_raw"]).abs().gt(1e-9).sum()),
                     other_cols_equal_corr=all(np.allclose(d[c], V2[c], equal_nan=True) for c in num if c not in (VIL, BL, VIL + "_raw", BL + "_raw"))))
T = pd.DataFrame(rows); T.to_csv(f"{XD}/B279_panel_diff.csv", index=False, encoding="utf-8-sig"); print(T.to_string())
