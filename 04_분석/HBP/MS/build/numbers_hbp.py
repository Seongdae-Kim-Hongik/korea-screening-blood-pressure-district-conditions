#  Outputs = numbers_hbp.json, gi_hbp.csv. The only source of numbers in the manuscript.
import os, json, unicodedata, numpy as np, pandas as pd
from scipy.stats import spearmanr, norm
from decimal import Decimal, ROUND_HALF_UP
def round(x, nd=None):
    v = Decimal(repr(float(x)))
    if not v.is_finite(): return float(x)
    q = v.quantize(Decimal(1) if not nd else Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return int(q) if nd is None else float(q)
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.abspath(os.path.join(HERE, "..", "..")); AN = os.path.dirname(B); ROOT = os.path.dirname(AN); PAN = os.path.join(ROOT, "02_패널")
from rroot_hbp import ap as _ap, RESULTS_ROOT as _RR
RS = lambda v="std3": _ap(f"results_{v}"); NFC = lambda s: unicodedata.normalize("NFC", str(s))
SHP = os.environ.get("ST_SHP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "data", "boundary", "final.shp"))
VARS = {"walking_rate": "ext__walking_rate", "moderate_pa_rate": "moderate_pa_rate", "public_sport_fac": "ext__public_sport_fac_per100k", "village_sport_fac": "ext__village_sport_fac_per100k",
        "obesity_rate": "obesity_rate", "high_risk_drinking": "ext__high_risk_drinking", "smoking_rate": "ext__smoking_rate", "screening_uptake": "ext__screening_uptake",
        "im_specialists": "im_specialists_per_100k", "basic_livelihood_rate": "basic_livelihood_rate",
        "urban_population_share": "urban_population_share", "physicians_per_1000": "physicians_per_1000", "sex_ratio": "sex_ratio", "fiscal_independence": "fiscal_independence", "pop80_share": "pop80_share"}
HYP = list(VARS)[:10]; ROB = ["public_sport_fac", "obesity_rate", "basic_livelihood_rate"]
def tab(f, v="std3"):
    d = pd.read_csv(os.path.join(RS(v), f)); d["cov"] = d["cov"].astype(str); return d
CRED = {}
def get(d, c):
    r = d[d["cov"] == c].iloc[0]; return [round(float(r.IRR), 3), round(float(r.lo), 3), round(float(r.hi), 3)]
def credflag(f, v="std3"):
    d = tab(f, v); out = {}
    for k, c in VARS.items():
        if (d["cov"] == c).any():
            r = d[d["cov"] == c].iloc[0]; out[k] = bool(r.cred) if "cred" in d else bool(float(r.lo) > 1 or float(r.hi) < 1)
    return out
N = {}
P = pd.read_csv(_ap("panel_HBP_std3.csv")); P["fbd_region"] = P.fbd_region.map(NFC)
N["n_rows"] = len(P); N["n_districts"] = P.fbd_region.nunique(); N["cases_total_m"] = round(P.cases.sum() / 1e6, 2); N["exam_total_m"] = round(P.offset.sum() / 1e6, 1)
g = P.groupby("year"); N["rate"] = {int(k): round(100 * v, 2) for k, v in (g.cases.sum() / g.offset.sum()).items()}
N["exam"] = {int(k): round(v / 1e6, 2) for k, v in g.offset.sum().items()}; N["cases"] = {int(k): round(v / 1e6, 2) for k, v in g.cases.sum().items()}
L = P.groupby("fbd_region").apply(lambda d: d.cases.sum() / d.E.sum(), include_groups=False)
N["sir_min"], N["sir_max"] = round(L.min(), 2), round(L.max(), 2); N["sir_p10"], N["sir_p90"] = round(L.quantile(.1), 2), round(L.quantile(.9), 2); N["p90p10"] = round(L.quantile(.9) / L.quantile(.1), 2)
N["sir_top"] = [[r, round(v, 2)] for r, v in L.sort_values(ascending=False).head(8).items()]; N["sir_bottom"] = [[r, round(v, 2)] for r, v in L.sort_values().head(8).items()]
P["dens"] = P.population / (P.area_m2 / 1e6)
D = P.groupby("fbd_region").agg(sf=("ext__public_sport_fac_per100k_raw", "mean"), up=("ext__screening_uptake_raw", "mean"), dens=("dens", "mean"), p80=("pop80_share_raw", "mean"), ob=("obesity_rate_raw", "mean"), pa=("basic_livelihood_rate_raw", "mean"))
N["rho_sf_dens"] = round(spearmanr(D.sf, D.dens).correlation, 2); N["rho_sf_p80"] = round(spearmanr(D.sf, D.p80).correlation, 2)
N["rho_sir_sf"] = round(spearmanr(L.reindex(D.index), D.sf).correlation, 2); N["rho_sir_up"] = round(spearmanr(L.reindex(D.index), D.up).correlation, 2)
# Window-wise description (Table 1)
WIN = {"2019-2021": (2019, 2021), "2022-2024": (2022, 2024), "2019-2024": (2019, 2024)}
raw = {k: (VARS[k] + "_raw") for k in VARS}; assert all(c in P for c in raw.values()), [c for c in raw.values() if c not in P]
T1 = {}
for w, (a, b) in WIN.items():
    s = P[P.year.between(a, b)]; sw = s.groupby("fbd_region").apply(lambda d: d.cases.sum() / d.E.sum(), include_groups=False)
    T1[w] = dict(n=len(s), cases=float(s.cases.sum()), exam=float(s.offset.sum()), rate=float(s.cases.sum() / s.offset.sum()), sir_med=float(sw.median()), sir_p10=float(sw.quantile(.1)), sir_p90=float(sw.quantile(.9)),
                 cov={k: [float(s[raw[k]].mean()), float(s[raw[k]].std())] for k in VARS})
N["T1"] = T1
mo = pd.read_csv(os.path.join(RS(), "S6_moran_year.csv")); N["moran_min"], N["moran_max"] = round(mo.moran_I.min(), 2), round(mo.moran_I.max(), 2)
N["kendall_w"] = round(float(pd.read_csv(os.path.join(RS(), "S12_persistence.csv")).iloc[0].kendall_W), 2)
Y = P.pivot_table(index="fbd_region", columns="year", values="SIR"); N["rho_2019_2024"] = round(spearmanr(Y[2019], Y[2024]).correlation, 2)
# Gi* (593 graph, self included) - 7-year log SIR
import geopandas as gpd
G = open(_ap("graph_593.graph")).read().split("\n"); nreg = int(G[0]); nb = {}
for line in G[1:]:
    t = line.split()
    if len(t) >= 2: nb[int(t[0])] = [int(x) for x in t[2:]]
area = pd.DataFrame({"fbd_region": gpd.read_file(SHP)["region"].values}); area["fbd_region"] = area.fbd_region.map(NFC); assert len(area) == nreg
id2r = dict(zip(range(1, nreg + 1), area.fbd_region))
x = np.log(L.reindex([id2r[i] for i in range(1, nreg + 1)]).values); assert not np.isnan(x).any(); xb, sd = x.mean(), x.std(); gi = []
for i in range(1, nreg + 1):
    w = np.zeros(nreg); w[i - 1] = 1; w[[j - 1 for j in nb.get(i, [])]] = 1; W = w.sum()
    gi.append(((w * x).sum() - xb * W) / (sd * np.sqrt((nreg * (w ** 2).sum() - W ** 2) / (nreg - 1))))
GI = pd.DataFrame({"fbd_region": [id2r[i] for i in range(1, nreg + 1)], "SIR": np.exp(x), "z": gi}); GI["p"] = 2 * norm.sf(GI.z.abs())
GI["cls"] = np.where((GI.p < 0.05) & (GI.z > 0), "hot", np.where((GI.p < 0.05) & (GI.z < 0), "cold", "other"))
S6 = pd.read_csv(os.path.join(RS(), "S6_spatial_RR.csv")); S6["fbd_region"] = S6.fbd_region.map(NFC); GI = GI.merge(S6[["fbd_region", "sigungu_cd"]], on="fbd_region", validate="one_to_one")
GI.to_csv(os.path.join(HERE, "gi_hbp.csv"), index=False, encoding="utf-8-sig")
SIDO = {"서울": "Seoul", "부산": "Busan", "대구": "Daegu", "인천": "Incheon", "광주": "Gwangju", "대전": "Daejeon", "울산": "Ulsan", "세종": "Sejong", "경기": "Gyeonggi", "강원": "Gangwon", "충청북": "Chungbuk",
        "충청남": "Chungnam", "전라북": "Jeonbuk", "전라남": "Jeonnam", "경상북": "Gyeongbuk", "경상남": "Gyeongnam", "제주": "Jeju"}
GI["sido"] = GI.fbd_region.map(lambda r: next(v for k, v in SIDO.items() if r.startswith(k)))
for c in ("hot", "cold"):
    s = GI[GI.cls == c]; N[f"gi_{c}"] = len(s); N[f"gi_{c}_sido"] = s.sido.value_counts().to_dict(); N[f"gi_{c}_sir_med"] = round(s.SIR.median(), 2)
    N[f"gi_{c}_gun"] = int(s.fbd_region.str.endswith("군").sum()); N[f"gi_{c}_gu"] = int(s.fbd_region.str.endswith("구").sum()); N[f"gi_{c}_si"] = len(s) - N[f"gi_{c}_gun"] - N[f"gi_{c}_gu"]
DD = D.join(GI.set_index("fbd_region").cls); N["hc"] = {c: {k: round(float(DD[DD.cls == c][k].median()), 2) for k in ("sf", "up", "dens", "p80", "ob", "pa")} for c in ("hot", "other", "cold")}
# Models
M = tab("S3_main_IRR.csv"); N["main"] = {k: get(M, VARS[k]) for k in VARS}
F = pd.read_csv(os.path.join(RS(), "S3_main_fit.csv")).iloc[0]; N["waic_main"] = float(F.WAIC); N["phi"] = float(F.phi); N["n_hot_bym"] = int(F.n_hotspot); N["n_cold_bym"] = int(F.n_coldspot)
N["resid_moran"] = float(F.resid_moran_I); N["resid_moran_p"] = float(F.resid_moran_p); N["obs_moran"] = float(F.obs_moran_I)
LK = pd.read_csv(os.path.join(RS(), "S1_likelihood.csv")); N["waic_forced"] = float(LK[LK.family == "nbinomial"].WAIC.iloc[0]); N["waic_forced_pois"] = float(LK[LK.family == "poisson"].WAIC.iloc[0])
hy = pd.read_csv(os.path.join(RS(), "S3_main_hyper.csv")); N["hyper"] = [[round(v, 3) if isinstance(v, (int, float)) and not isinstance(v, bool) else v for v in r] for r in hy.values.tolist()]
NC = tab("S3_negcontrol.csv"); N["nc"] = {c.replace("ext__", ""): get(NC, c) for c in NC["cov"]}
MV = pd.read_csv(os.path.join(RS(), "S7_multiverse_summary.csv")); MV["cov"] = MV["cov"].astype(str)
N["mv"] = {k: [round(float(MV[MV["cov"] == VARS[k]].cred_frac.iloc[0]), 3), round(float(MV[MV["cov"] == VARS[k]].sign_agree.iloc[0]), 3), int(MV[MV["cov"] == VARS[k]].n_specs.iloc[0])] for k in HYP}
for t in ("KH_typeI", "KH_typeII", "KH_typeIII", "KH_typeIV"):
    f = "S9_typeI_IRR.csv" if t == "KH_typeI" else f"S43_part_{t}.csv"
    d = tab(f); N[t] = {k: get(d, VARS[k]) for k in VARS}; N[t + "_waic"] = float(d.WAIC.iloc[0])
d = pd.read_csv(os.path.join(RS(), "S50_resid_moran_by_spec.csv")).set_index("spec"); N["rm_spec"] = {s: round(float(d.loc[s, "resid_moran_I"]), 2) for s in d.index}
for a in ("E1_lag1", "E2_lag2", "D1_spatial_plus", "C4_sido_year_iid", "C1_poisson_lognormal", "G1_kchs_ma3"):
    d = tab(f"S41_part_{a}.csv"); N[a] = {k: get(d, VARS[k]) for k in VARS if (d["cov"] == VARS[k]).any()}
for a in ("no_spatial", "iid_only", "icar_besag", "RSR"):
    d = tab(f"S43_part_{a}.csv"); N[a] = {k: get(d, VARS[k]) for k in VARS if (d["cov"] == VARS[k]).any()}
N["nco"] = {}
for a in ("HTNTC", "UNDXHC"):
    d = tab(f"S41_part_H1_nco_{a}.csv"); N["nco"].update({f"{a}|{k}": get(d, VARS[k]) for k in VARS})
W = tab("S4_window_IRR.csv"); N["win"] = {f"{k}|{w}": get(W[W.window == w], VARS[k]) for k in VARS for w in W.window.unique()}
RET = pd.read_csv(os.path.join(RS(), "S41_retention_by_cov.csv")); N["ret"] = {k: [int(RET[RET["cov"] == VARS[k]].kept.iloc[0]), int(RET[RET["cov"] == VARS[k]].n_specs.iloc[0])] for k in ROB if (RET["cov"] == VARS[k]).any()}
EV = pd.read_csv(os.path.join(RS(), "S41_evalues.csv")); N["evalue"] = {k: [float(EV[EV["cov"] == VARS[k]].E_point.iloc[0]), float(EV[EV["cov"] == VARS[k]].E_limit.iloc[0])] for k in ROB if (EV["cov"] == VARS[k]).any()}
VP = pd.read_csv(os.path.join(RS(), "S42_variance_partition.csv")).set_index("component"); N["vp"] = {k: round(100 * float(v), 1) for k, v in VP.share_of_linear_predictor_var.items()}
PPC = pd.read_csv(os.path.join(RS(), "S42_ppc.csv")).iloc[0]; N["ppc95"] = round(100 * PPC.coverage95, 1)
OOS = pd.read_csv(os.path.join(RS(), "S41_oos2024.csv")).iloc[0]; N["oos_cov"] = round(100 * OOS.coverage95, 1); N["oos_mape"] = round(OOS.median_abs_pct_error, 1)
RG = pd.read_csv(os.path.join(RS(), "S50_region_slopes.csv")); N["reg"] = {f"{r.covariate}|{r.region}": [r.IRR, r.lo, r.hi] for r in RG.itertuples()}
_ph = os.path.join(RS(), "S46_hbp_posthoc.csv")
if os.path.exists(_ph): PH = pd.read_csv(_ph); N["ph"] = {f"{r.analysis}|{r.cov}": [round(r.IRR, 3), round(r.lo, 3), round(r.hi, 3)] for r in PH.itertuples()}
LK5 = pd.read_csv(os.path.join(RS(), "S1c_likelihood5.csv")); N["lik5"] = {r.family: float(r.WAIC) for r in LK5.itertuples()}
LC = pd.read_csv(os.path.join(RS(), "S1c_likelihood5_coef.csv")); N["lik5c"] = {f"{r.model}|{r.cov}": [r.est, r.lo, r.hi] for r in LC.itertuples()}
RF = pd.read_csv(os.path.join(RS(), "S1b_refit_twice.csv")).iloc[0]; N["refit"] = dict(dwaic=float(RF.dWAIC), dcoef=float(RF.max_abs_dlogcoef))
RM = pd.read_csv(os.path.join(RS(), "S8_residual_moran.csv")); r2 = RM[RM.quantity == "pearson_residual_area_mean"].iloc[0]; N["resid_moran2"] = [float(r2.moran_I), float(r2.expected_I), float(r2.p_perm)]
GN = pd.read_csv(os.path.join(B, "results_gate", "S0_judgement_national.csv")); GP = pd.read_csv(os.path.join(B, "results_gate", "S0_judgement_province.csv"))
gt = GN[GN.sex == "T"].set_index("year"); gp = GP[(GP.sex == "T") & (GP.year != 2018)]
N["gate"] = dict(r_min=float(gp.r_flag_vs_sbp130.min()), r_max=float(gp.r_flag_vs_sbp130.max()), ratio2013=float(gt.loc[2013, "ratio_flag_to_sbp130"]), ratio2024=float(gt.loc[2024, "ratio_flag_to_sbp130"]),
                 sbp_min=float(gt.loc[2013:2024, "pct_sbp130"].min()), sbp_max=float(gt.loc[2013:2024, "pct_sbp130"].max()), exam2018_m=round(float(gt.loc[2018, "metab_examinees"]) / 1e6, 1),
                 share2018=float(gt.loc[2018, "metab_over_bp_measured"]), f2018=float(GN[(GN.sex == "F") & (GN.year == 2018)].pct_flagged_hbp.iloc[0]),
                 pct=dict((int(y), float(v)) for y, v in gt.pct_flagged_hbp.dropna().items()), sbp130=dict((int(y), float(v)) for y, v in gt.pct_sbp130.items()))
for v in ("s577", "s2", "sc", "sp", "aux", "full"):
    if not os.path.exists(os.path.join(RS(v), "S3_main_IRR.csv")): continue
    d = tab("S3_main_IRR.csv", v); N[v] = {k: get(d, VARS[k]) for k in VARS if (d["cov"] == VARS[k]).any()}
    f = pd.read_csv(os.path.join(RS(v), "S3_main_fit.csv")).iloc[0]; N[v + "_fit"] = dict(phi=float(f.phi), obs_moran=float(f.obs_moran_I), n=int(f.n_obs), waic=float(f.WAIC))
A = pd.read_csv(_ap("panel_HBP_aux.csv")); ga = A.groupby("year"); N["rate_aux"] = {int(k): round(100 * v, 2) for k, v in (ga.cases.sum() / ga.offset.sum()).items()}
N["cases_aux_m"] = round(A.cases.sum() / 1e6, 2); N["n_rows_aux"] = len(A)
for t2, key in (("HTNTC", "rho_htnt"), ("UNDXHC", "rho_undxh")):   # Regional correlation between comparison outcomes and the 7-year SIR
    c2 = pd.read_csv(os.path.join(AN, t2, f"panel_{t2}.csv")).merge(pd.read_csv(os.path.join(PAN, f"{t2}_Estd.csv")), on=["year", "fbd_region"]); c2["fbd_region"] = c2.fbd_region.map(NFC)
    S2 = c2.groupby("fbd_region").apply(lambda d: d.cases.sum() / d.E_std.sum(), include_groups=False); j = pd.concat([L, S2], axis=1).dropna(); N[key] = [round(spearmanr(j[0], j[1]).correlation, 2), len(j)]
S6r = pd.read_csv(os.path.join(RS(), "S6_spatial_RR.csv")); N["rr_s"] = [round(S6r.RR.min(), 2), round(S6r.RR.max(), 2), round(S6r.RR.quantile(.1), 2), round(S6r.RR.quantile(.9), 2)]
N["n_hyp"] = 10; N["chance_n"] = round(10 * 0.05, 2); N["mv_n"] = 200
N["cred"] = {"main": credflag("S3_main_IRR.csv"), "KH_typeI": credflag("S9_typeI_IRR.csv"), **{t: credflag(f"S43_part_{t}.csv") for t in ("KH_typeII", "KH_typeIII", "KH_typeIV", "no_spatial", "RSR")},
             **{a: credflag(f"S41_part_{a}.csv") for a in ("E1_lag1", "E2_lag2", "D1_spatial_plus")}, **{v: credflag("S3_main_IRR.csv", v) for v in ("sp", "aux", "full", "s2", "s577", "sc")}}
RX = os.path.join(B, "results_std3_extra"); SCw = pd.read_csv(_ap("HM_setcompare_HBP_std3.csv")).set_index("set").WAIC
N["waic_same"] = [float(SCw["REF_forced_only"]), float(SCw["S1_narrative_full"])]; assert N["waic_same"][0] == N["waic_forced"], "same-run fixed adjustment only = S1_likelihood nbinomial"   # #5 same-run pair
AG = pd.read_csv(os.path.join(RX, "A205_gate_threshold_sens.csv"), encoding="utf-8-sig"); a2 = AG[AG.rule.str.startswith("②") & AG.original].iloc[0]; a3 = AG[AG.rule.str.startswith("③") & AG.original].iloc[0]
PD = pd.read_csv(os.path.join(RX, "B279_panel_diff.csv"), encoding="utf-8-sig").set_index("panel")
N["pa_fix"] = dict(collapse_cells=int(a2.n_cells_2019_24), collapse_cities=int(a2.n_regions), diff_cells=int(PD.loc["corr", "bl_cells_diff_vs_orig"]), village_cells=int(PD.loc["corr", "village_cells_diff_vs_orig"]), adj_k=int(str(a3.threshold).split("=")[1]), adj_cells=int(a3.n_cells_2019_24))
assert AG[AG.rule.str.startswith("②")].n_cells_2019_24.nunique() == 1 and N["pa_fix"]["village_cells"] == 42 and N["pa_fix"]["diff_cells"] == int(PD.loc["blonly", "bl_cells_diff_vs_orig"]), N["pa_fix"]   # #9
RMf = pd.read_csv(os.path.join(RS(), "S8_residual_moran.csv")); MT = pd.read_csv(os.path.join(RS(), "S0_repro_meta.csv")).iloc[0]
N["moran_perm"] = dict(nperm=int(RMf.nperm.iloc[1]), seed=int(MT.seed_moran_resid)); assert N["moran_perm"]["nperm"] == 999
WS = pd.read_csv(os.path.join(RX, "B145_waic_diff_se.csv")); _ws = lambda a, b: WS[(WS.model_A == a) & (WS.model_B == b)].iloc[0]
N["waicse"] = dict(main_waic=float(_ws("main", "KH_II").WAIC_A), d_main_II=float(-_ws("main", "KH_II").dWAIC_B_minus_A), z_II_IV=round(abs(float(_ws("KH_II", "KH_IV").z)), 1))
assert abs(float(_ws("main", "KH_II").WAIC_B) - N["KH_typeII_waic"]) < 0.05 and N["waicse"]["d_main_II"] > 0, N["waicse"]   # #11
RX2 = os.path.join(B, "results_std3_extra2"); _x2 = lambda f: pd.read_csv(os.path.join(RX2, f), encoding="utf-8-sig")
def _irr2(d):
    d = d.copy(); d["cov"] = d["cov"].astype(str); out = {}
    for k, c in VARS.items():
        r = d[d["cov"] == c].iloc[0]; out[k] = dict(raw=[float(r.IRR), float(r.lo), float(r.hi)], v=[round(float(r.IRR), 3), round(float(r.lo), 3), round(float(r.hi), 3)], cred=bool(r.cred), P_gt1=float(r.P_gt1) if "P_gt1" in r else None)
        assert out[k]["cred"] == (float(r.lo) > 1 or float(r.hi) < 1), (k, "cred column = unrounded interval")
    return out
_M2 = pd.read_csv(os.path.join(RX, "S43_part_WAICPT_main.csv"), encoding="utf-8-sig"); _M2["cov"] = _M2["cov"].astype(str); _CV = _x2("00_compare_vs_main.csv")
for _an, _f in (("bound", "D145_excl_boundary_2019_24.csv"), ("log1p", "B079b_all_log1p_z.csv")):
    _d = _x2(_f); _o = _irr2(_d); _c = _CV[_CV.analysis == _f.split("_")[0]].set_index("cov")
    for k, c in VARS.items():   # Principal-model values in the comparison table = same-run refit (S43_part_WAICPT_main, same as the reference row of the supplementary extra table); alternative values = individual CSVs
        assert abs(float(_c.loc[c, "IRR_main"]) - float(_M2[_M2["cov"] == c].IRR.iloc[0])) < 1e-9 and abs(float(_c.loc[c, "IRR_alt"]) - _o[k]["raw"][0]) < 1e-12, (_an, k)
        assert bool(_c.loc[c, "verdict_change"]) == (_o[k]["cred"] != N["cred"]["main"][k]) and bool(_c.loc[c, "cred_main"]) == N["cred"]["main"][k], (_an, k)
    N["x2_" + _an] = dict(irr=_o, waic=float(_d.WAIC.iloc[0]), n_obs=int(_d.n_obs.iloc[0]), n_regions=int(_d.n_regions.iloc[0]), phi=float(_d.phi.iloc[0]),
                         changed=[k for k in VARS if _o[k]["cred"] != N["cred"]["main"][k]])
assert N["x2_bound"]["changed"] == [] and (N["x2_bound"]["n_obs"], N["x2_bound"]["n_regions"]) == (1362, 227), N["x2_bound"]["changed"]
assert N["x2_log1p"]["changed"] == ["public_sport_fac", "physicians_per_1000"] and not N["x2_log1p"]["irr"]["public_sport_fac"]["cred"] and N["x2_log1p"]["irr"]["obesity_rate"]["cred"] and N["x2_log1p"]["irr"]["basic_livelihood_rate"]["cred"] and N["x2_log1p"]["irr"]["physicians_per_1000"]["cred"], N["x2_log1p"]["changed"]
assert N["x2_log1p"]["n_obs"] == N["n_rows"] and all((N["x2_log1p"]["irr"][k]["raw"][0] < 1) == (N["main"][k][0] < 1) for k in ROB)   # Same direction
N["x2_main_same"] = dict(irr=_irr2(_M2), waic=float(_CV.WAIC_main.iloc[0])); assert abs(N["x2_main_same"]["waic"] - float(_M2.WAIC.iloc[0])) < 0.05
N["x2_log1p"]["dwaic"] = N["x2_log1p"]["waic"] - N["x2_main_same"]["waic"]; assert 36.5 < N["x2_log1p"]["dwaic"] < 36.7, N["x2_log1p"]["dwaic"]
_V = _x2("D163_variance_partition_CrI.csv").set_index("component")
N["x2_vp"] = {c: dict(plugin=float(r.share_plugin), med=float(r.draw_median), lo=float(r.draw_lo95), hi=float(r.draw_hi95), n=int(r.n_draws)) for c, r in _V.iterrows() if c != "linear_predictor_total"}
_VP0 = pd.read_csv(os.path.join(RS(), "S42_variance_partition.csv")).set_index("component").share_of_linear_predictor_var
assert all(abs(N["x2_vp"][c]["plugin"] - float(_VP0[c])) < 5e-4 for c in N["x2_vp"]), "point estimate reproduces S42"
assert all(N["x2_vp"][c]["lo"] < N["x2_vp"][c]["plugin"] < N["x2_vp"][c]["hi"] for c in ("spatial_structured", "fixed_forced_controls", "fixed_hypothesis")), "point estimate within the sample interval"
assert N["x2_vp"]["fixed_hypothesis"]["hi"] < N["x2_vp"]["fixed_forced_controls"]["lo"] or N["x2_vp"]["fixed_hypothesis"]["hi"] < N["x2_vp"]["fixed_forced_controls"]["hi"]
assert N["x2_vp"]["fixed_forced_controls"]["hi"] < N["x2_vp"]["spatial_structured"]["lo"], "structural >> fixed adjustment, intervals overlap"
_GB = _x2("D169b_gi_hbp_BH.csv"); _GB["fbd_region"] = _GB.fbd_region.map(NFC); _GJ = GI[["fbd_region", "p", "cls"]].merge(_GB[["fbd_region", "p", "cls", "q_BH", "cls_BH"]], on="fbd_region", suffixes=("", "_b"), validate="one_to_one")
assert len(_GJ) == 229 and (abs(_GJ.p - _GJ.p_b) < 1e-12).all() and (_GJ.cls == _GJ.cls_b).all(), "input = gi_hbp"
from statsmodels.stats.multitest import multipletests as _mt
assert (abs(_mt(_GJ.p.values, method="fdr_bh")[1] - _GJ.q_BH.values) < 1e-12).all(), "q_BH = BH(p) check"   # Check only (values come from the result file)
_vc = _GJ.cls_BH.value_counts()
N["x2_gibh"] = dict(hot=int(_vc.get("hot", 0)), cold=int(_vc.get("cold", 0)), other=int(_vc.get("other", 0)), flip=int(((_GJ.cls == "hot") & (_GJ.cls_BH == "cold")).sum() + ((_GJ.cls == "cold") & (_GJ.cls_BH == "hot")).sum()),
                    new=int(((_GJ.cls == "other") & (_GJ.cls_BH != "other")).sum()), qmax_hot=float(_GJ[_GJ.cls == "hot"].q_BH.max()), qmax_cold=float(_GJ[_GJ.cls == "cold"].q_BH.max()))
assert (N["x2_gibh"]["hot"], N["x2_gibh"]["cold"], N["x2_gibh"]["flip"], N["x2_gibh"]["new"]) == (14, 27, 0, 0) and (N["gi_hot"], N["gi_cold"]) == (30, 36), N["x2_gibh"]
_D2 = _x2("D264_forced_vs_main_compare.csv").set_index("quantity"); _FO = _x2("D264_forced_only.csv"); _FO["cov"] = _FO["cov"].astype(str)
N["x2_d264"] = {q: dict(spearman=float(r.spearman), pearson=float(r.pearson), sd_forced=float(r.sd_forced_only), sd_main=float(r.sd_main), sd_ratio=float(r.sd_ratio_main_over_forced)) for q, r in _D2.iterrows()}
_b = _D2.loc["BYM2_total_area_effect_logRR"]
N["x2_d264_fit"] = dict(waic_forced=float(_b.WAIC_forced), waic_main=float(_b.WAIC_main), n_hot_forced=int(_b.n_hot_forced), n_cold_forced=int(_b.n_cold_forced), n_hot_main=int(_b.n_hot_main), n_cold_main=int(_b.n_cold_main), agree=float(_b.class_agree), phi_forced=float(_b.phi_forced), phi_main=float(_b.phi_main),
                        forced_irr={r["cov"]: dict(raw=[float(r.IRR), float(r.lo), float(r.hi)], cred=bool(r.cred)) for _, r in _FO.iterrows()})
assert abs(N["x2_d264_fit"]["waic_main"] - N["x2_main_same"]["waic"]) < 1e-6 and N["x2_d264"]["BYM2_total_area_effect_logRR"]["spearman"] > 0.98 and N["x2_d264"]["BYM2_total_area_effect_logRR"]["sd_ratio"] > 0.99, N["x2_d264"]
#  RR_comp_SD = exp(log RR x SD_comp / SD_total), interval ends alike. SD = sample SD over the 1,374 district-year cells (ddof=1; ratios, so ddof does not matter).
#  IRR, lo and hi in the result file are saved with 3 decimals by irr() in 88g -> conversion uses those values; the credible verdict uses the result-file cred column (unrounded quantiles at fitting).
_BWf = pd.read_csv(os.path.join(RS(), "S41_part_bw_twoway.csv")); _BWf["cov"] = _BWf["cov"].astype(str); _BWf = _BWf.set_index("cov"); N["bw_sd"] = {}
for _k in ROB:
    _v = VARS[_k]; _x = P[_v].astype(float); assert _x.notna().all() and abs(_x.std(ddof=0) - 1) < 1e-6, (_v, "standardised columns")
    _mi = P.groupby("fbd_region")[_v].transform("mean"); _mt = P.groupby("year")[_v].transform("mean")
    _comp = {"between": _mi, "within": _x - _mi - _mt + _x.mean()}; _sdt = float(_x.std(ddof=1)); N["bw_sd"][_k] = {"sd_total": _sdt}
    for _pt, _s in _comp.items():
        _r = _BWf.loc[f"{_v}__{_pt}"]; _f = float(_s.std(ddof=1)) / _sdt
        _raw = [float(_r.IRR), float(_r.lo), float(_r.hi)]; _new = [float(np.exp(np.log(q) * _f)) for q in _raw]
        _c = bool(_r.cred)
        # Monotone transform (positive multiple) -> whether the interval excludes 1 does not change; check agreement with the cred column when a stored limit is not exactly 1.000
        assert all((a > 1) == (b > 1) and (a < 1) == (b < 1) for a, b in zip(_raw, _new)), (_v, _pt)
        if _raw[1] != 1.0 and _raw[2] != 1.0: assert _c == (_raw[1] > 1 or _raw[2] < 1) == (_new[1] > 1 or _new[2] < 1), (_v, _pt)
        N["bw_sd"][_k][_pt] = dict(sd=float(_s.std(ddof=1)), ratio=_f, raw=_raw, per_comp_sd=_new, cred=_c, cred_after=_c)
assert [N["bw_sd"][k]["within"]["cred"] for k in ROB] == [True, False, True], "within component credible = result file (public sports facilities and public assistance yes, obesity no)"
json.dump(N, open(os.path.join(HERE, "numbers_hbp.json"), "w"), ensure_ascii=False, indent=1, default=float)
if __name__ == "__main__":
    print({k: N[k] for k in ("cases_total_m", "exam_total_m", "rate", "sir_p10", "sir_p90", "p90p10", "gi_hot", "gi_cold", "gi_hot_sido", "gi_cold_sido", "hc", "kendall_w", "rho_2019_2024", "moran_min", "moran_max", "rm_spec", "vp", "ppc95", "oos_cov", "evalue", "rate_aux", "rho_sf_dens")})
