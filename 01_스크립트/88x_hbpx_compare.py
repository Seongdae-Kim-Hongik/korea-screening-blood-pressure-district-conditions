# 88x_hbpx_compare.py - compares the additional analyses of 88x with the same-run principal-model refit (00_compare_vs_main.csv) and adds Benjamini-Hochberg q values to the Gi* classes (gi_hbp_BH.csv).
# Inputs = 88x outputs in results_std3_extra2/ (forced_cmp_main_refit, bound_excl_2019_24, all_log1p_z, forced_only) and MS/build/gi_hbp.csv written by numbers_hbp.py. Read only, no new fits.
import os, sys, numpy as np, pandas as pd
A = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "04_분석", "HBP")
X = os.path.join(A, "results_std3_extra2"); rd = lambda f: pd.read_csv(os.path.join(X, f), encoding="utf-8-sig")
M = rd("forced_cmp_main_refit.csv")
rows = []
for lab, f in (("bound", "bound_excl_2019_24.csv"), ("log1p", "all_log1p_z.csv"), ("forced_only", "forced_only.csv")):
    Y = rd(f).set_index("cov"); wa = float(Y.WAIC.iloc[0])
    for _, m in M.iterrows():   # the 15 principal-model terms; terms missing from the alternative are blank with verdict_change False
        y = Y.loc[m["cov"]] if m["cov"] in Y.index else None
        rows.append(dict(analysis=lab, cov=m["cov"], role=m["role"], IRR_main=m.IRR, lo_main=m.lo, hi_main=m.hi, P_gt1_main=m.P_gt1, cred_main=bool(m.cred),
                         IRR_alt=None if y is None else y.IRR, lo_alt=None if y is None else y.lo, hi_alt=None if y is None else y.hi, P_gt1_alt=None if y is None else y.P_gt1,
                         cred_alt=None if y is None else bool(y.cred), WAIC_main=m.WAIC, WAIC_alt=wa, verdict_change=False if y is None else bool(m.cred) != bool(y.cred)))
pd.DataFrame(rows).to_csv(os.path.join(X, "00_compare_vs_main.csv"), index=False, encoding="utf-8-sig")
d = pd.read_csv(os.path.join(A, "MS", "build", "gi_hbp.csv"), encoding="utf-8-sig"); p = d.p.values; n = len(p)
o = np.argsort(p); q = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]; Q = np.empty(n); Q[o] = np.minimum(q, 1)
d["q_BH"] = Q; d["cls_BH"] = np.where((d.q_BH < 0.05) & (d.z > 0), "hot", np.where((d.q_BH < 0.05) & (d.z < 0), "cold", "other"))
d.to_csv(os.path.join(X, "gi_hbp_BH.csv"), index=False, encoding="utf-8-sig")
print("rows", len(rows), "BH", d.cls_BH.value_counts().to_dict())
