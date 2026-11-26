#!/usr/bin/env python3
#  Inputs (read only): results_std3/{S20_fitted_main, S3_main_IRR, S3_negcontrol, S41_nco_detail, S41_evalues, S41_noise_rubin, S41_part_*, S43_part_*}.csv, results_std3_extra/S43_part_*.csv, 00_shp/final.shp
#  Outputs: 04_분석/HBP/02_민감도/ HBP_S_obs_fit_resid_map.png, HBP_S_negative_controls.png, HBP_S_evalues.png, HBP_S_imputation_noise.png, HBP_S_sensitivity_atlas.png (300 dpi)
#        results_std3_extra/S31_atlas_long.csv, S31_atlas_rows.csv, S20_obs_fit_resid.csv
import os, glob, unicodedata, numpy as np, pandas as pd, geopandas as gpd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
NFC = lambda s: unicodedata.normalize("NFC", str(s))
B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "04_분석", "HBP"); R = f"{B}/results_std3"; RX = f"{B}/results_std3_extra"; O = f"{B}/02_민감도"; os.makedirs(O, exist_ok=True)
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})
HYP = ["ext__walking_rate", "moderate_pa_rate", "ext__public_sport_fac_per100k", "ext__village_sport_fac_per100k", "obesity_rate", "ext__high_risk_drinking", "ext__smoking_rate", "ext__screening_uptake", "im_specialists_per_100k", "basic_livelihood_rate"]
LAB = {"ext__walking_rate": "Walking practice", "moderate_pa_rate": "Moderate PA", "ext__public_sport_fac_per100k": "Public sports facilities", "ext__village_sport_fac_per100k": "Village sports facilities",
       "obesity_rate": "Obesity", "ext__high_risk_drinking": "High-risk drinking", "ext__smoking_rate": "Smoking", "ext__screening_uptake": "Screening uptake", "im_specialists_per_100k": "IM specialists", "basic_livelihood_rate": "Basic-livelihood recipients"}
FOC = ["ext__public_sport_fac_per100k", "obesity_rate", "basic_livelihood_rate"]
MAIN = pd.read_csv(f"{R}/S3_main_IRR.csv").set_index("cov")
F = pd.read_csv(f"{R}/S20_fitted_main.csv"); F["fbd_region"] = F.fbd_region.map(NFC); F["mu"] = F.fitted_RR * F.E
def agg(x): a = x.groupby("fbd_region")[["cases", "E", "mu"]].sum(); a["SIR_obs"] = a.cases / a.E; a["RR_fit"] = a.mu / a.E; a["resid"] = a.cases / a.mu; return a
G = gpd.read_file(os.environ.get("ST_SHP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "boundary", "final.shp"))); G["region"] = G.region.map(NFC)
PER = [("2019-2024", F), ("2019-2021", F[F.year <= 2021]), ("2022-2024", F[F.year >= 2022])]
AG = []
for nm, d in PER: a = agg(d).reset_index(); a["period"] = nm; AG.append(a)
AG = pd.concat(AG); AG.to_csv(f"{RX}/S20_obs_fit_resid.csv", index=False, encoding="utf-8-sig")
assert set(AG.fbd_region) <= set(G.region)
fig, axs = plt.subplots(3, 3, figsize=(9.5, 11))
for i, (nm, _) in enumerate(PER):
    a = G.merge(AG[AG.period == nm], left_on="region", right_on="fbd_region", how="left")
    for j, (col, ttl, lim) in enumerate([("SIR_obs", "Observed SIR", 0.25), ("RR_fit", "Fitted RR (principal model)", 0.25), ("resid", "Residual (observed / fitted)", 0.05)]):
        ax = axs[i, j]; a.plot(column=col, ax=ax, cmap="RdBu_r", norm=TwoSlopeNorm(1, 1 - lim, 1 + lim), linewidth=0.1, edgecolor="grey", legend=True, legend_kwds={"shrink": 0.6})
        ax.set_axis_off(); ax.set_title(f"{ttl}\n{nm}", fontsize=8)
plt.tight_layout(); fig.savefig(f"{O}/HBP_S_obs_fit_resid_map.png", dpi=300, facecolor="white"); plt.close(fig)
NC = pd.read_csv(f"{R}/S3_negcontrol.csv"); ND = pd.read_csv(f"{R}/S41_nco_detail.csv"); RD = pd.read_csv(f"{RX}/S43_part_negctl_road.csv")
rows = [("Exposure: " + r.label_en, r.IRR, r.lo, r.hi, r.cred) for r in NC.itertuples()]
rd = RD[RD["cov"] == "road_pavement_rate"].iloc[0]; rows.append(("Exposure: road pavement rate (added)", rd.IRR, rd.lo, rd.hi, bool(rd.cred)))
for r in ND.itertuples(): rows.append((f"Outcome {r.analysis.replace('H1_nco_', '')}: {LAB.get(r.cov, r.cov)}", r.IRR, r.lo, r.hi, bool(r.cred)))
for c in FOC: rows.append((f"Principal HBP: {LAB[c]}", MAIN.loc[c, "IRR"], MAIN.loc[c, "lo"], MAIN.loc[c, "hi"], bool(MAIN.loc[c, "cred"])))
D = pd.DataFrame(rows, columns=["label", "IRR", "lo", "hi", "cred"])
fig, ax = plt.subplots(figsize=(6.5, 0.32 * len(D) + 1)); y = np.arange(len(D))[::-1]
ax.errorbar(D.IRR, y, xerr=[D.IRR - D.lo, D.hi - D.IRR], fmt="o", color="black", ms=3.5, capsize=2); ax.scatter(D.IRR[D.cred], y[D.cred.values], color="black", s=18, zorder=3)
ax.axvline(1, color="grey", lw=0.6); ax.set_yticks(y); ax.set_yticklabels(D.label, fontsize=7); ax.set_xlabel("Rate ratio per 1 SD (95% CrI)")
plt.tight_layout(); fig.savefig(f"{O}/HBP_S_negative_controls.png", dpi=300, facecolor="white"); plt.close(fig)
# ── 3. E-value ──
EV = pd.read_csv(f"{R}/S41_evalues.csv")
fig, ax = plt.subplots(figsize=(5.2, 2.4)); y = np.arange(len(EV))[::-1]
ax.barh(y + 0.18, EV.E_point, 0.34, color="#4d4d4d", label="E-value, point estimate"); ax.barh(y - 0.18, EV.E_limit, 0.34, color="#bdbdbd", label="E-value, CrI limit nearer 1")
for yy, a, b in zip(y, EV.E_point, EV.E_limit): ax.text(a + 0.005, yy + 0.18, f"{a:.2f}", va="center", fontsize=7); ax.text(b + 0.005, yy - 0.18, f"{b:.2f}", va="center", fontsize=7)
ax.set_xlim(1, max(EV.E_point) * 1.08); ax.set_yticks(y); ax.set_yticklabels([LAB.get(c, c) for c in EV["cov"]]); ax.set_xlabel("E-value (risk-ratio scale)"); ax.legend(fontsize=6.5, frameon=False, loc="lower right")
plt.tight_layout(); fig.savefig(f"{O}/HBP_S_evalues.png", dpi=300, facecolor="white"); plt.close(fig)
# -- 4. Imputation uncertainty propagation (G2 noise 20 draws + Rubin) --
NZ = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{R}/S41_part_G2_noise_r*.csv"))]); RB = pd.read_csv(f"{R}/S41_noise_rubin.csv").set_index("cov")
fig, axs = plt.subplots(1, 3, figsize=(9, 3.6), sharey=False)
for ax, c in zip(axs, FOC):
    d = NZ[NZ["cov"] == c].reset_index(drop=True); yy = np.arange(len(d))[::-1] + 2
    ax.errorbar(d.IRR, yy, xerr=[d.IRR - d.lo, d.hi - d.IRR], fmt="o", color="#808080", ms=2.5, capsize=1.5, lw=0.8)
    ax.errorbar([RB.loc[c, "IRR_pooled"]], [0.5], xerr=[[RB.loc[c, "IRR_pooled"] - RB.loc[c, "lo"]], [RB.loc[c, "hi"] - RB.loc[c, "IRR_pooled"]]], fmt="D", color="black", ms=4, capsize=2)
    ax.errorbar([MAIN.loc[c, "IRR"]], [-0.6], xerr=[[MAIN.loc[c, "IRR"] - MAIN.loc[c, "lo"]], [MAIN.loc[c, "hi"] - MAIN.loc[c, "IRR"]]], fmt="s", color="black", mfc="white", ms=4, capsize=2)
    ax.axvline(1, color="grey", lw=0.6); ax.set_title(LAB[c], fontsize=8); ax.set_yticks([-0.6, 0.5] + list(yy)); ax.set_yticklabels(["Principal", "Rubin pooled (20)"] + [f"Draw {i+1}" for i in range(len(d))], fontsize=5.5)
fig.supxlabel("Rate ratio per 1 SD (95% CrI); covariates re-imputed with noise, 20 draws", fontsize=8)
plt.tight_layout(); fig.savefig(f"{O}/HBP_S_imputation_noise.png", dpi=300, facecolor="white"); plt.close(fig)
# -- 5. Sensitivity maps (covariate x specification grid) --
L = []
for f in sorted(glob.glob(f"{R}/S43_part_*.csv")) + sorted(glob.glob(f"{RX}/S43_part_*.csv")):
    x = pd.read_csv(f)
    if "cov" not in x or x["cov"].isna().all(): continue
    an = x.analysis.iloc[0]; src = "results_std3_extra" if f.startswith(RX) else "results_std3"
    if an.startswith("WAICPT_") or an in ("panel_corr", "phi_prior_pc"): continue   # Refits with the same specification as the principal model or the earlier KH are duplicates and excluded
    for r in x[x["cov"].isin(HYP)].itertuples(): L.append(dict(source=src, family="S43", analysis=an, cov=r.cov, IRR=r.IRR, lo=r.lo, hi=r.hi, cred=bool(r.cred)))
for f in sorted(glob.glob(f"{R}/S41_part_*.csv")):
    x = pd.read_csv(f); an = x.analysis.iloc[0]
    if an.startswith("G2_noise"): continue
    for r in x[x["cov"].isin(HYP)].itertuples(): L.append(dict(source="results_std3", family="S41", analysis=an, cov=r.cov, IRR=r.IRR, lo=r.lo, hi=r.hi, cred=bool(r.cred)))
for c in HYP:
    if c in RB.index: L.append(dict(source="results_std3", family="S41", analysis="G2_noise_rubin20", cov=c, IRR=RB.loc[c, "IRR_pooled"], lo=RB.loc[c, "lo"], hi=RB.loc[c, "hi"], cred=bool(RB.loc[c, "n_cred"] >= 0) and (RB.loc[c, "lo"] > 1 or RB.loc[c, "hi"] < 1)))
    L.append(dict(source="results_std3", family="main", analysis="principal", cov=c, IRR=MAIN.loc[c, "IRR"], lo=MAIN.loc[c, "lo"], hi=MAIN.loc[c, "hi"], cred=bool(MAIN.loc[c, "cred"])))
A = pd.DataFrame(L); A.to_csv(f"{RX}/S31_atlas_long.csv", index=False, encoding="utf-8-sig")
def grp(an):
    for k, g in [("principal", "0 Principal"), ("main_queen", "1 Neighbours/priors"), ("knn", "1 Neighbours/priors"), ("pc_", "1 Neighbours/priors"), ("phi_prior", "1 Neighbours/priors"), ("icar", "2 Spatial structure"), ("iid_only", "2 Spatial structure"),
                 ("no_spatial", "2 Spatial structure"), ("RSR", "2 Spatial structure"), ("D1_", "2 Spatial structure"), ("KH_", "3 Space-time"), ("bw_", "3 Space-time"), ("C", "4 Likelihood/time"), ("B3_", "5 Age/offset"), ("E_", "5 Age/offset"),
                 ("urban", "6 Confounding/access"), ("negctl", "6 Confounding/access"), ("access", "6 Confounding/access"), ("E0_", "7 Timing/measurement"), ("E1_", "7 Timing/measurement"), ("E2_", "7 Timing/measurement"),
                 ("G", "7 Timing/measurement"), ("F3_", "7 Timing/measurement"), ("panel_", "7 Timing/measurement"), ("F1_", "8 Sample"), ("F2_", "8 Sample"), ("H4_", "8 Sample"), ("H1_", "9 Negative-control outcomes")]:
        if an.startswith(k): return g
    return "9 Other"
rows = sorted(A.analysis.unique(), key=lambda a: (grp(a), a)); grps = [grp(a) for a in rows]
V = np.full((len(rows), len(HYP)), np.nan); C = np.full(V.shape, "", dtype=object)
for i, an in enumerate(rows):
    for j, c in enumerate(HYP):
        x = A[(A.analysis == an) & (A["cov"] == c)]
        if len(x):
            ir = float(x.IRR.iloc[0]); V[i, j] = np.log(ir); cr = bool(x.cred.iloc[0]); same = np.sign(np.log(ir)) == np.sign(np.log(MAIN.loc[c, "IRR"]))
            C[i, j] = "●" if cr and same else ("×" if cr else "○")
lim = 0.03
fig, ax = plt.subplots(figsize=(8.6, 0.15 * len(rows) + 2.4))
im = ax.imshow(np.clip(V, -lim, lim), aspect="auto", cmap="RdBu_r", norm=TwoSlopeNorm(0, -lim, lim))
for i in range(len(rows)):
    for j in range(len(HYP)):
        if C[i, j]: ax.text(j, i, C[i, j], ha="center", va="center", fontsize=5, color="black")
ax.set_xticks(range(len(HYP))); ax.set_xticklabels([LAB[c] for c in HYP], rotation=40, ha="right", fontsize=7); ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=4.8)
prev = None
for i, g in enumerate(grps):
    if g != prev and i > 0: ax.axhline(i - .5, color="black", lw=0.5)
    if g != prev: ax.text(len(HYP) - 0.3, i - .1, g[2:], fontsize=5.5, va="top", ha="left", style="italic"); prev = g
ax.set_xlim(-.5, len(HYP) - .5)
cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.015, pad=0.1, aspect=40); cb.set_label("log rate ratio per 1 SD (clipped at ±0.03); ● same direction credible, ○ not credible, × opposite direction credible", fontsize=6); cb.ax.tick_params(labelsize=6)
plt.tight_layout(); fig.savefig(f"{O}/HBP_S_sensitivity_atlas.png", dpi=300, facecolor="white"); plt.close(fig)
pd.DataFrame({"group": grps, "analysis": rows}).to_csv(f"{RX}/S31_atlas_rows.csv", index=False, encoding="utf-8-sig")
S = A[A["cov"].isin(FOC)].assign(same=lambda d: d.apply(lambda r: np.sign(np.log(r.IRR)) == np.sign(np.log(MAIN.loc[r["cov"], "IRR"])), axis=1))
print(S.groupby("cov").apply(lambda d: pd.Series(dict(n=len(d), cred_same=int((d.cred & d.same).sum()), not_cred=int((~d.cred).sum()), opposite=int((d.cred & ~d.same).sum())))))
print(len(rows), "atlas rows; figures in", O)
