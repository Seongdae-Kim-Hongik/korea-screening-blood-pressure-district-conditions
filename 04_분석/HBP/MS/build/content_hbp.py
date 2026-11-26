import os, re, json
import pandas as _pd
from content_intro_methods import INTRO as _INTRO, METHODS as _M0
HERE = os.path.dirname(os.path.abspath(__file__)); N = json.load(open(os.path.join(HERE, "numbers_hbp.json")))
AN = os.path.abspath(os.path.join(HERE, "..", "..")); from rroot_hbp import ap as _ap, RESULTS_ROOT as _RR; RS = _ap("results_std3")
def rcsv(f, d=RS): return _pd.read_csv(os.path.join(d, f))
def th(x, d=0): return f"{x:,.{d}f}"
def f3(r): return f"{r[0]:.3f} ({r[1]:.3f}-{r[2]:.3f})"
def ci(k, src="main"):
    e, lo, hi = (N[src][k] if isinstance(src, str) else src); return f"{e:.3f} (95% CrI {lo:.3f}-{hi:.3f})"
def tc(k, src): return f3(N[src][k] if isinstance(src, str) else src)
def cs(k, src="main"):
    e, lo, hi = N[src][k]; return f"RR {e:.3f}; 95% CrI {lo:.3f}-{hi:.3f}"
def nco(t, k): return f3(N["nco"][f"{t}|{k}"])
def pct(x): return f"{100 * x:.0f}%"
def pf(p):
    s = "<i>P</i> < 0.001" if p < 0.001 else f"<i>P</i> = {p:.3f}"
    return re.sub(r"P</i> ?= ?0\.000", "P</i> < 0.001", s)
R2 = N["r2"]; R = N["rate"]; RA = N.get("rate_aux", {}); G = N["gate"]; MV = N["mv"]; HC = N["hc"]
KHS = ("KH_typeI", "KH_typeII", "KH_typeIII", "KH_typeIV")
def rng(k, srcs=KHS): v = [N[s][k][0] for s in srcs]; return f"{min(v):.3f}-{max(v):.3f}"
kh_best = min(("KH_typeII", "KH_typeIII", "KH_typeIV"), key=lambda t: N[t + "_waic"]); KHB = {"KH_typeII": "II", "KH_typeIII": "III", "KH_typeIV": "IV"}[kh_best]
assert kh_best == "KH_typeII" and N["waicse"]["z_II_IV"] < 1.96, "Lowest WAIC = type II, not claimed beyond 1.96 SE of IV"
CR = N["cred"]; RN = {"KH_typeI": "I", "KH_typeII": "II", "KH_typeIII": "III", "KH_typeIV": "IV"}
def kh_list(k, want):   # Public sports facilities etc.: list of KH types whose credible status equals want ("types II and IV" / "type III")
    t = [RN[x] for x in ("KH_typeI", "KH_typeII", "KH_typeIII", "KH_typeIV") if CR[x].get(k) == want]
    return "no type" if not t else ("type " + t[0] if len(t) == 1 else "types " + (" and ".join(t) if len(t) == 2 else ", ".join(t[:-1]) + ", and " + t[-1]))
def credword(src, k): return "credible" if CR[src].get(k) else "with a CrI including 1"
assert all(MV[k][0] == 1.0 for k in ("basic_livelihood_rate", "obesity_rate", "public_sport_fac")), {k: MV[k] for k in ("basic_livelihood_rate", "obesity_rate", "public_sport_fac")}
assert all(CR[t]["basic_livelihood_rate"] and CR[t]["obesity_rate"] for t in ("KH_typeI", "KH_typeII", "KH_typeIII", "KH_typeIV")), "KH: public assistance and obesity credible in all types"
assert not CR["sp"]["public_sport_fac"] and not CR["sp"]["obesity_rate"] and not CR["sp"]["basic_livelihood_rate"], "All 3 lost with the population denominator"
assert not CR["no_spatial"]["basic_livelihood_rate"] and not CR["RSR"]["basic_livelihood_rate"] and not CR["aux"]["basic_livelihood_rate"] and not CR["full"]["basic_livelihood_rate"], "Public assistance lost in 4 specifications"
assert CR[kh_best]["public_sport_fac"] and CR["D1_spatial_plus"]["public_sport_fac"] and CR["aux"]["public_sport_fac"] and CR["full"]["public_sport_fac"], "Specifications in which sports facilities remain"
assert not CR["KH_typeIII"]["public_sport_fac"], "KH type III: sports facilities include 1"
assert not CR["E2_lag2"]["public_sport_fac"] and not CR["s2"]["public_sport_fac"], "Specifications in which sports facilities are lost"
_W = rcsv("S4_window_IRR.csv"); _w = lambda w, c: bool(_W[(_W.window == w) & (_W["cov"] == c)].cred.iloc[0])
_SF, _OB, _PA, _WK = "ext__public_sport_fac_per100k", "obesity_rate", "basic_livelihood_rate", "ext__walking_rate"
assert _w("W1_2019-21", _SF) and not _w("W2_2022-24", _SF), "Window-specific sports facilities claim"
assert _w("W1_2019-21", _OB) and not _w("W1_2019-21", _PA) and _w("W2_2022-24", _PA) and not _w("W2_2022-24", _OB), "Window-specific obesity and public assistance claim"
assert all(not (N["nc"][k][1] > 1 or N["nc"][k][2] < 1) for k in ("hit_and_run_rate", "traffic_culture_index", "fires_per_10000")), "Negative controls: all 3 include 1"
assert CR["aux"]["public_sport_fac"] and CR["full"]["public_sport_fac"] and not any(CR[v][k] for v in ("aux", "full") for k in ("obesity_rate", "basic_livelihood_rate")), "Auxiliary and full periods: only sports facilities remain"
assert CR["D1_spatial_plus"]["obesity_rate"] and not CR["E2_lag2"]["obesity_rate"], "Spatial+: obesity remains; 2-year lag: obesity lost"
assert all((N["lik5c"]["binomial_olre|" + c][0] > 1) == (N["main"][k][0] > 1) for k, c in (("basic_livelihood_rate", "basic_livelihood_rate"), ("obesity_rate", "obesity_rate"), ("public_sport_fac", "ext__public_sport_fac_per100k"))), "Same direction across likelihoods"
_C4 = rcsv("S41_part_C4_sido_year_iid.csv"); _c4 = lambda c: bool(_C4[_C4["cov"] == c].cred.iloc[0])
assert _c4(_SF) and _c4(_OB) and _c4(_PA), "Province-by-year: 3 credible"
assert not any(CR["main"][k] for k in ("walking_rate", "moderate_pa_rate", "village_sport_fac", "high_risk_drinking", "smoking_rate", "screening_uptake", "im_specialists")), "Remaining 7 include 1"
assert CR["KH_typeIII"]["walking_rate"] and CR["KH_typeIV"]["walking_rate"] and not CR["main"]["walking_rate"], "KH III and IV: walking credible"
assert CR["RSR"]["walking_rate"] and N["RSR"]["walking_rate"][0] > 1 > N["main"]["walking_rate"][0], "RSR: walking sign reversal"
def _part(a): d = rcsv(f"S41_part_{a}.csv"); return lambda c: bool(d[d["cov"] == c].cred.iloc[0])
_y20, _y19 = _part("F2_drop_year_2020"), _part("F2_drop_year_2019")
assert _y20(_PA) and not _y20(_OB) and not _y20(_SF), "Excluding 2020"
assert _y19(_PA) and _y19(_OB) and _y19(_SF), "Excluding 2019: 3 remain"
_NZ = rcsv("S41_noise_rubin.csv").set_index("cov"); NOISE_OB = [float(_NZ.loc[_OB, c]) for c in ("IRR_pooled", "lo", "hi")]; NOISE_OB_N = (int(_NZ.loc[_OB, "n_cred"]), int(_NZ.loc[_OB, "m"]))
assert NOISE_OB_N[0] < NOISE_OB_N[1] and int(_NZ.loc[_PA, "n_cred"]) == int(_NZ.loc[_SF, "n_cred"]) == NOISE_OB_N[1], "Noise replacement: only obesity partly lost"
_FIT = rcsv("S3_main_fit.csv").iloc[0]; assert int(_FIT.n_unobserved) == 0
_P = _pd.read_csv(_ap("panel_HBP_std3.csv"), usecols=["cases"]); assert _P.cases.min() > 0, "No zero cells"
NOSP_WAIC = float(rcsv("S43_part_no_spatial.csv").WAIC.iloc[0]); assert NOSP_WAIC > N["waic_main"]
_RB = rcsv("S1b_refit_twice.csv").iloc[0]; REFIT_WAIC = float(_RB.WAIC1); assert float(_RB.WAIC1) == float(_RB.WAIC2) and abs(REFIT_WAIC - N["lik5"]["nbinomial"]) < 0.05
REFIT_DIFF = round(REFIT_WAIC - N["waic_main"], 1) + 0.0; assert REFIT_DIFF == 0.0 and abs(N["waic_same"][1] - N["waic_main"]) < 0.05, (REFIT_DIFF, N["waic_same"], N["waic_main"])
_MY = rcsv("S11b_moran_yearly_EB.csv"); MORAN_TAU = float(_MY.trend_tau.iloc[0]); MORAN_TAU_P = float(_MY.trend_p.iloc[0])
_SP = rcsv("S7_multiverse_specs.csv"); NV_MIN, NV_MAX = int(_SP.nvar.min()), int(_SP.nvar.max()); assert len(_SP) == N["mv_n"]
_MS = rcsv("S7_multiverse_summary.csv"); assert all(bool(r.robust) == (r.cred_frac >= 0.75 and r.sign_agree >= 0.95) for _, r in _MS.iterrows()), "75% and 95% rules"
def _pairs(f): L = open(f).read().split("\n"); return int(sum(int(l.split()[1]) for l in L[1:] if len(l.split()) >= 2) / 2)
N_EDGES = _pairs(os.path.join(RS, "nb_HBP.graph")); N_EDGES_Q = _pairs(_ap("results_s577", "nb_HBP.graph")); assert (N_EDGES, N_EDGES_Q) == (593, 577)
assert N["gi_hot_gu"] == 0 and N["gi_hot_gun"] + N["gi_hot_si"] == N["gi_hot"] and N["gi_cold_gun"] + N["gi_cold_si"] + N["gi_cold_gu"] == N["gi_cold"]
assert N["rho_sf_dens"] < 0 < N["rho_sf_p80"]
VP = rcsv("S42_variance_partition.csv").set_index("component").share_of_linear_predictor_var; VP_SUM = 100 * float(VP[["fixed_covariates", "spatial_structured", "spatial_unstructured", "year_effects"]].sum())
assert VP_SUM < 99, "Sum of variance shares < 100"
assert all(N["nco"][f"UNDXHC|{k}"][1] < 1 < N["nco"][f"UNDXHC|{k}"][2] for k in ("basic_livelihood_rate", "obesity_rate")), "New suspected-case outcomes: 2 include 1"

RX = os.path.join(AN, "results_std3_extra")
EXTRA = [("urban_quintile", "Urban population share as quintiles"), ("urban_rw2", "Urban population share as a smooth (20 bins, second-order random walk)"), ("negctl_road", "Road paving rate added"),
         ("urban_q5_plus_road", "Urban quintiles and road paving rate"), ("access_outside", "Share of care used outside the district added"), ("access_clinics", "Clinics per 100,000 residents added"), ("access_both", "Both care-use measures added"),
         ("phi_prior_pc", "Mixing-parameter prior PC(0.5, 2/3), same-run refit"), ("phi_prior_beta11", "Mixing-parameter prior Beta(1, 1)"), ("phi_prior_jeffreys", "Mixing-parameter prior Beta(0.5, 0.5)"),
         ("panel_orig", "Panel before both corrections"), ("panel_vonly", "Village sports facility correction only"), ("panel_blonly", "Public assistance correction only"), ("panel_corr", "Both corrections (principal panel), same-run refit"),
         ("E_fixed2015", "Expected counts from fixed 2015 national rates"), ("E_f75_0.9", "Rates at 75 years or older × 0.9"), ("E_f75_1.1", "Rates at 75 years or older × 1.1")]
XD = {a: rcsv(f"S43_part_{a}.csv", RX) for a, _ in EXTRA}
for _a, _d in XD.items():   # Text claim: in every additional specification the three associations are credible in the same direction as the principal model (unrounded cred column)
    for _c in (_SF, _OB, _PA):
        _r = _d[_d["cov"] == _c].iloc[0]; assert bool(_r.cred) and (float(_r.IRR) > 1) == (N["main"][{_SF: "public_sport_fac", _OB: "obesity_rate", _PA: "basic_livelihood_rate"}[_c]][0] > 1), (_a, _c)
BW = rcsv("S41_part_bw_twoway.csv").set_index("cov")
def bwv(c, part): return float(BW.loc[f"{c}__{part}", "IRR"])
assert NOISE_OB[0] < N['main']['obesity_rate'][0], 'Shrinkage claim'
assert R2['region_dwaic'][_OB] < 0 and R2['region_dwaic'][_SF] < 0 < R2['region_dwaic'][_PA], 'Regional WAIC direction claim'
assert R2['mk_crit']['p'] < 0.05 and R2['mk_sbp']['p'] >= 0.05, 'National criterion rising, systolic without trend'
assert CR['E1_lag1']['public_sport_fac'] and not CR['E2_lag2']['public_sport_fac'], '"the longer lag" claim (1-year lag remains, 2-year lag lost)'
assert all(bool(BW.loc[f"{c}__{p_}", "cred"]) for c in (_SF, _PA) for p_ in ("between", "within")) and bool(BW.loc[f"{_OB}__between", "cred"]) and not bool(BW.loc[f"{_OB}__within", "cred"]), "Decomposition credible claim"
SETC = rcsv("HM_setcompare_HBP_std3.csv", _RR).set_index("set").WAIC
WF_SAME, WN_SAME = float(SETC["REF_forced_only"]), float(SETC["S1_narrative_full"]); assert WF_SAME == N["waic_forced"] and abs(WN_SAME - REFIT_WAIC) < 0.05
X145, XLG, XGB = N["x2_bound"]["irr"], N["x2_log1p"]["irr"], N["x2_gibh"]
BOUND_LAB = f"Excluding 2 districts with boundary changes ({N['x2_bound']['n_regions']} districts)"
ROB_K = ("public_sport_fac", "obesity_rate", "basic_livelihood_rate")
assert all(X145[k]["cred"] and (X145[k]["raw"][0] > 1) == (N["main"][k][0] > 1) for k in ROB_K) and not N["x2_bound"]["changed"], "Boundary exclusion: the three associations credible in the same direction (part of \"all 3 remained credible\"); 0 changes across 15 terms"
N_FURTHER = len(EXTRA) + 1; assert N_FURTHER == 18
N_SAMERUN = sum("same-run refit" in lab for _, lab in EXTRA); N_FURTHER_DISTINCT = N_FURTHER - N_SAMERUN; assert (N_SAMERUN, N_FURTHER_DISTINCT) == (2, 16)   # Final check: the two same-run refit rows are not separate specifications
assert not XLG["public_sport_fac"]["cred"] and XLG["public_sport_fac"]["raw"][0] < 1 < XLG["public_sport_fac"]["raw"][2] and XLG["obesity_rate"]["cred"] and XLG["basic_livelihood_rate"]["cred"], "All log1p: sports facilities CrI includes 1, obesity and public assistance credible"
assert (XGB["hot"], XGB["cold"], XGB["flip"]) == (14, 27, 0)

TITLE = "Local deprivation, obesity and sports facilities explain little of the district pattern of elevated blood pressure at Korean health screening"
assert ":" not in TITLE and "229" not in TITLE and "standardi" not in TITLE.lower()
KEYWORDS = "Hypertension; Metabolic syndrome; Mass screening; Antihypertensive agents; Small-area analysis; Spatial analysis; Korea"
REPO = "korea-screening-blood-pressure-district-conditions"
RUNNING = "Elevated blood pressure at screening in Korean districts"
GH, GC = N["gi_hot_sido"], N["gi_cold_sido"]
def top(d, n=2): return sorted(d.items(), key=lambda x: -x[1])[:n]

ABSTRACT = [
("Background", "The blood pressure criterion of the metabolic syndrome counts measured elevation and antihypertensive treatment together, yet area differences in it may be read as differences in cardiovascular risk."),
("Objectives", "To map elevated blood pressure at national health screening across Korean districts and test whether district characteristics explain its geography."),
("Methods", f"Ecological study of screening statistics for {N['n_districts']} districts, 2019-2024, with sex- and age-standardized expected counts. Bayesian spatio-temporal models related counts to 10 characteristics, with space-time interactions, alternative denominators and periods, and treated and newly suspected hypertension as comparison outcomes."),
("Results", f"Overall, {N['cases_total_m']:.1f} of {N['exam_total_m']:.1f} million annual examinee records met the criterion. The crude national share meeting it was {G['pct']['2013']:.1f}% in 2013 and {G['pct']['2024']:.1f}% in 2024, whereas measured systolic pressure of 130 mm Hg or higher stayed at {G['sbp_min']:.0f}-{G['sbp_max']:.0f}%. District ratios ranged from {N['sir_p10']:.2f} to {N['sir_p90']:.2f} (10th-90th percentile) with a stable ranking. Per standard deviation, conditional on the structured district effect, the criterion was higher with more public assistance recipients (rate ratio {N['main']['basic_livelihood_rate'][0]:.3f}) and obesity ({N['main']['obesity_rate'][0]:.3f}) and lower with more public sports facilities ({N['main']['public_sport_fac'][0]:.3f}); none of the 3 associations held in every specification or period, and the contribution of the 10 characteristics had a variance equal to {N['vp']['fixed_hypothesis']:.0f}% of that of the full linear predictor."),
("Conclusions", "The geography of elevated blood pressure at screening was stable, and the district characteristics examined accounted for little modeled variation. Because the criterion counts treatment, area comparisons should separate treated from untreated blood pressure."),
]

INTRO = _INTRO
_N2018 = rcsv("S0_judgement_national.csv", os.path.join(AN, "results_gate"))
GT = {"n_districts": N["n_districts"], "n_rows": th(N["n_rows"]), "share2018": 100 * G["share2018"], "pa_cells": N["pa_fix"]["collapse_cells"], "pa_cities": N["pa_fix"]["collapse_cities"]}
METHODS = [tuple([h] + [p.format(**GT) for p in ps]) for h, *ps in _M0]
METHODS += [
("Statistical analysis",
 f"Counts were modeled with a negative binomial likelihood, with the log of expected counts as the offset, a Besag-York-Mollié 2 district effect on a contact graph of {N_EDGES} neighboring pairs [@riebler2016intuitive], and first-order random-walk and independent year effects; the graph and the penalized complexity priors [@simpson2017penalising] are described in the Supplementary Methods. The widely applicable information criterion (WAIC) preferred the negative binomial over the Poisson likelihood, and no district-year had a zero count. Without the district effect, the WAIC rose to {th(NOSP_WAIC, 1)}, supporting a spatial term. Space-time interactions, although better fitting, were sensitivity analyses because they absorb the within-district variation over time that informs a nationwide association. Rate ratios (RRs) are interpreted as ratios of standardized prevalence. Characteristics were standardized to 1 standard deviation (SD) and reported as RRs with 95% credible intervals (CrIs); an association was credible when the unrounded CrI excluded 1, so an upper limit displayed as 1.000 can be credible. With {N['n_hyp']} characteristics, about {N['chance_n']:.1f} intervals would be expected to exclude 1 by chance. Models were fitted with integrated nested Laplace approximation [@rue2009approximate] (R-INLA 25.10.19) in R 4.6.0 (R Foundation for Statistical Computing, Vienna, Austria) [@web:rcore2026]. Residual spatial autocorrelation was tested with a 2-sided permutation test of Moran's <i>I</i> ({N['moran_perm']['nperm']} permutations, fixed seed), assuming exchangeability of residuals across districts. Exploratory hot and cold spots of the 6-year ratio were identified with the Getis-Ord Gi* statistic (<i>P</i> < 0.05, without correction for multiple testing) [@ord1995local], and stability was assessed with yearly Moran's <i>I</i> and Kendall's <i>W</i>.",
 f"Robustness was assessed in 5 ways (Supplementary Methods). First, adapting multiverse analysis [@steegen2016increasing] to covariate choice, {N['mv_n']} models used random subsets of {NV_MIN} to {NV_MAX} of the 10 characteristics with the 5 adjustments; a characteristic was subset-stable when its CrI excluded 1 in at least 75% of the subsets containing it, with at least 95% sign agreement. Second, Knorr-Held space-time interactions of types I-IV were added [@knorrheld2000bayesian], and the type with the lowest WAIC among types II-IV was reported. Third, an areal-data variant of Spatial+ using graph eigenvectors [@dupont2022spatial], restricted spatial regression [@hodges2010adding], province-by-year effects, alternative year and district effects, lagged characteristics, and 4 further likelihoods were fitted. Fourth, the principal model was refitted to 2 comparison outcomes from other screening tables: examinees already treated for hypertension and examinees newly suspected of hypertension (140/90 mm Hg or higher without treatment); these do not partition the criterion and were compared informally and by Spearman correlation of district ratios. Fifth, the model was refitted with alternative graphs, adjustments, expected counts, and periods, including 2 equal periods (2019-2021 and 2022-2024) set before modeling. Approximate E-values were computed for credible associations, treating the RR per 1 SD as a risk ratio [@vanderweele2017sensitivity], and variance ratios of model components were estimated from posterior means. The between-within split and region-specific slopes were post hoc. Reporting followed the STROBE statement (checklist in the Supplementary material)."),
("Ethics",
 "The Institutional Review Board of Hongik University approved the study (7002340-202511-HR-012; continuing review 7002340-202611-HR-040) and waived informed consent because only published aggregate statistics were used."),
]

def gi_list(d):
    it = sorted(d.items(), key=lambda x: -x[1]); parts = [f"{v} in {k}" for k, v in it]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", and " + parts[-1]
WN = N["win"]
def wtc(k, w): return f3(WN[f"{k}|{w}"])
RESULTS = [
("Elevated blood pressure across districts",
 f"In 2019-2024, {N['cases_total_m']:.1f} of {N['exam_total_m']:.1f} million annual examinee records (repeat examinees counted yearly) met the criterion, {R['2019']:.1f}% in 2019 and {R['2024']:.1f}% in 2024 (Fig. 1B; Table 1; Supplementary Tables §national§ and §sexage§). The 6-year standardized ratio ranged from {N['sir_p10']:.2f} to {N['sir_p90']:.2f} between the 10th and 90th percentiles (90th/10th percentile ratio {N['p90p10']:.2f}). Yearly Moran's <i>I</i> was {N['moran_min']:.2f} to {N['moran_max']:.2f} without a monotonic trend (Mann-Kendall τ = {MORAN_TAU:.2f}), Kendall's <i>W</i> was {N['kendall_w']:.2f}, and the rank correlation between 2019 and 2024 was {N['rho_2019_2024']:.2f} (Supplementary Table §moran§).",
 f"Of {N['gi_hot']} hot spots, {sum(v for _, v in top(GH))} were in {top(GH)[0][0]} and {top(GH)[1][0]}, and of {N['gi_cold']} cold spots, {sum(v for _, v in top(GC))} were in {top(GC)[0][0]} and {top(GC)[1][0]} ({XGB['hot']} and {XGB['cold']} after Benjamini-Hochberg correction; Fig. 1A; Supplementary Tables §hotcold§ and §mk§). Of {R2['sir_ge110']} districts with a ratio of 1.10 or higher, {R2['sir_ge110_hot']} were hot spots. Across districts, public sports facilities per 100,000 residents correlated with lower population density (Spearman <i>ρ</i> = {N['rho_sf_dens']:.2f}) and a larger share aged 80 years or older (<i>ρ</i> = {N['rho_sf_p80']:.2f}) and were higher in hot spots (Fig. 1C). The district ratio was correlated with the standardized ratios of treated hypertension (<i>ρ</i> = {N['rho_htnt'][0]:.2f}) and newly suspected hypertension (<i>ρ</i> = {N['rho_undxh'][0]:.2f})."),
("District characteristics",
 f"With the fixed adjustments only, the WAIC was {th(N['waic_forced_pois'],1)} for the Poisson and {th(N['waic_same'][0],1)} for the negative binomial likelihood, and {th(N['waic_same'][1],1)} with the 10 characteristics added in the same run (Table 2). The criterion was higher with more public assistance recipients ({cs('basic_livelihood_rate')}) and higher obesity ({cs('obesity_rate')}), and lower with more public sports facilities ({cs('public_sport_fac')}). The CrIs of the other 7 characteristics included 1. Relative to the variance of the full linear predictor, the variance of the contribution was {N['vp']['spatial_structured']:.0f}% for the structured district effect, {N['vp']['fixed_forced_controls']:.0f}% for the fixed adjustments, and {N['vp']['fixed_hypothesis']:.0f}% for the 10 characteristics (ratios, not additive shares; 95% intervals in Supplementary Table §vpci§). Residual Moran's <i>I</i> was {N['resid_moran2'][0]:.3f} (expected {N['resid_moran2'][1]:.3f}; 2-sided permutation <i>P</i> ≈ {N['resid_moran2'][2]:.2f}; other specifications in Supplementary Table §rmoran§; residual maps in Supplementary Table §ofr§ and Fig. S1), giving no evidence of positive residual autocorrelation."),
("Robustness",
 f"The associations with public assistance, obesity, and sports facilities were credible in all {MV['basic_livelihood_rate'][2]}, {MV['obesity_rate'][2]}, and {MV['public_sport_fac'][2]} covariate subsets that contained them, and the association with walking in none. Across Knorr-Held types I-IV, the public assistance and obesity associations remained credible; the sports facility association was credible in {kh_list('public_sport_fac', True)} but not in {kh_list('public_sport_fac', False)}, and in type {KHB}, which had the lowest WAIC ({th(N[kh_best + '_waic'],1)}, {th(N['waicse']['d_main_II'],0)} below the principal model but within {N['waicse']['z_II_IV']:.1f} standard errors of type IV), it was {credword(kh_best, 'public_sport_fac')} (Fig. 2; Supplementary Tables §struct§ and §waicse§ and Fig. S2). The association with walking became credible in types III and IV ({tc('walking_rate', 'KH_typeIII')} and {tc('walking_rate', 'KH_typeIV')}). With Spatial+ or province-by-year effects, all 3 remained credible. With restricted spatial regression or without a district effect, the public assistance CrI included 1 and the obesity RR rose to {tc('obesity_rate', 'RSR')} and {tc('obesity_rate', 'no_spatial')}, respectively; with restricted spatial regression, the walking RR reversed to {tc('walking_rate', 'RSR')}. With 2-year lags, the obesity and sports facility CrIs included 1, and without the age-80 adjustment, the sports facility CrI also included 1. In 2019-2021, the obesity ({wtc('obesity_rate', 'W1_2019-21')}) and sports facility ({wtc('public_sport_fac', 'W1_2019-21')}) associations were credible and the public assistance CrI included 1; in 2022-2024, of the 3, only the public assistance association was credible ({wtc('basic_livelihood_rate', 'W2_2022-24')}) (Supplementary Tables §period§ and §interact§).",
 f"With population-based expected counts, none of the 3 was credible ({tc('basic_livelihood_rate', 'sp')}, {tc('obesity_rate', 'sp')}, and {tc('public_sport_fac', 'sp')}); in 2013-2017 and in 2013-2024, only the sports facility association remained credible (Supplementary Table §alt§). In a separate refit comparing 5 likelihoods, a binomial likelihood with an observation-level random effect fitted best and gave odds ratios in the same directions (Supplementary Table §comp§). The CrIs of all 3 negative-control exposures included 1, and E-values were {N['evalue']['basic_livelihood_rate'][0]:.2f} for public assistance, {N['evalue']['obesity_rate'][0]:.2f} for obesity, and {N['evalue']['public_sport_fac'][0]:.2f} for sports facilities (Supplementary Figs. S3 and S4). Without 2020, the public assistance association remained credible, whereas the obesity and sports facility CrIs included 1; without 2019, when obesity was imputed, all 3 remained credible, and with 20 perturbations of the imputed values, the pooled obesity RR was attenuated from {N['main']['obesity_rate'][0]:.3f} to {f3(NOISE_OB)}, credible in {NOISE_OB_N[0]} of {NOISE_OB_N[1]} (Supplementary Table §further§ and Fig. S5; all 15 terms in Supplementary Table §all15§). In a between-within split, the sports facility and public assistance associations were credible between and within districts, and the obesity association only between (Supplementary Fig. S6). In {N_FURTHER_DISTINCT} further analyses (urbanicity, road paving, care use, priors, panel corrections, expected counts, and boundary changes), all 3 remained credible, but with log-transformed covariates the sports facility CrI included 1 (Supplementary Tables §extra§ and §log1p§). Region-specific slopes lowered the WAIC by {-R2['region_dwaic'][_OB]:.1f} for obesity and {-R2['region_dwaic'][_SF]:.1f} for sports facilities and raised it by {R2['region_dwaic'][_PA]:.1f} for public assistance (Supplementary Table §region§)."),
("Comparison outcomes",
 f"For examinees already treated for hypertension, the RR was {nco('HTNTC', 'basic_livelihood_rate')} for public assistance, {nco('HTNTC', 'obesity_rate')} for obesity, and {nco('HTNTC', 'public_sport_fac')} for sports facilities. For examinees newly suspected of hypertension, the corresponding RRs were {nco('UNDXHC', 'basic_livelihood_rate')}, {nco('UNDXHC', 'obesity_rate')}, and {nco('UNDXHC', 'public_sport_fac')}, the first 2 too imprecise to judge, and the RR was {nco('UNDXHC', 'im_specialists')} for internal medicine specialists (Fig. 2; Supplementary Table §comp§)."),
]

DISCUSSION = [
"Elevated blood pressure at screening varied modestly across Korean districts with a stable ranking, and its national rise was consistent with a growing treated component. In the principal model, the associations with public assistance and self-reported obesity were positive and that with public sports facilities negative, conditional on the structured district effect, but none held across all specifications, and the 10 characteristics accounted for little of the modeled variation, most of which was spatially structured.",
"### What the criterion counts",
"The metabolic syndrome criterion counts examinees with measured elevation and those taking antihypertensive drugs together [@alberti2009harmonizing]. Nationally, the share meeting it rose while the share with measured systolic elevation did not (trend tests in Supplementary Table §national§), as the number of Korean adults treated for hypertension grew [@kim2026korea]. This inference is indirect, because diastolic pressure of 85-89 mm Hg could not be separated, treated examinees may also have measured elevation, and the comparison was not age-standardized. Even so, a district with more treated hypertension can show more elevated blood pressure at screening, so area comparisons with this criterion combine burden and care in a single count.",
"### Deprivation, obesity, and treated hypertension",
"The public assistance estimate was further from 1 for treated hypertension than for newly suspected hypertension, although the 2 coefficients were not compared formally. In a national Korean survey, adults with less education were more likely to have diagnosed hypertension and to take antihypertensive drugs [@kim2026socioeconomic], and the public assistance rate also marks Medical Aid coverage, so a gradient that is clearer for treated hypertension may reflect established disease, care access, or both. The association depended on the specification, so it cannot be separated from district spatial structure or from who attends screening. The obesity association was small, depended on the specification, arose between rather than within districts (post hoc), and grew when the district effect was removed or made orthogonal, suggesting shared spatial structure rather than explanation.",
"### Sports facilities and physical activity",
"Facilities per resident are a coarse indicator of the activity opportunities linked to lower blood pressure [@cornelissen2013exercise; @jones2021neighborhood]. The sports facility estimate was small and not credible with type III interactions, the longer lag, population-based expected counts, log-transformed covariates, or without the oldest-age adjustment or the first pandemic year. The facility rate is highest in sparsely populated, older districts, including hot spots, where small denominators inflate the rate and examinee age structure was only approximated, so rurality and residual age structure may explain its between-district component (post hoc). Associations with walking, moderate-to-vigorous physical activity, high-risk drinking, smoking, and internal medicine specialists were not consistent, and no claim about facilities as a lever on blood pressure follows.",
"### Implications for comparing areas",
"As in United States counties [@olives2013prevalence] and Korean survey diagnoses [@lee2025regional], prevalence varied between small areas, but for clinicians and planners comparing populations on screening-based metabolic syndrome components, this criterion mixes untreated elevation with treatment. Reporting treated and untreated blood pressure separately, with age-standardized denominators of examinees, would make such comparisons more informative.",
"### Strengths and limitations",
"The analysis covered every district for 6 years, checked the criterion against measured blood pressure, fixed covariate sets before modeling, and tested associations across many specifications. It is ecological, and associations do not describe individuals [@morgenstern1995ecologic]. The criterion rests on blood pressure measured at a single screening visit and on self-reported treatment, and single readings can misclassify people near the thresholds [@muntner2019measurement]. The published statistics do not separate measured elevation from treatment, and the comparison outcomes come from other tables with different thresholds and denominators. The examinee age structure was approximated, obesity for 2019 was imputed, facility rows had to be corrected, screening attendance is lower in declining regions [@jeong2025regional], the main period includes the COVID-19 pandemic, inputs came from a frozen copy of the curated dataset, not its latest audited release, district characteristics may not describe where examinees work or seek care, and coefficients were assumed common nationwide. Many specifications were examined, the outcome selection and Gi* clusters were exploratory, and E-values were small. Applicability depends on screening attendance, treatment, and district structure, and the associations are fragile to residual confounding.",
]
CONCLUSION = ["Elevated blood pressure at Korean health screening varies modestly and stably across districts. Associations with district public assistance, obesity, and sports facilities depended on the specification and accounted for little of its modeled variation. Because the criterion counts treatment, area comparisons based on it should distinguish treated from untreated blood pressure."]
CLINICAL = [
"<b>Competency in medical knowledge:</b> The metabolic syndrome blood pressure criterion counts treated patients with those who have measured elevation, so a higher count may reflect more care as well as more untreated risk.",
"<b>Translational outlook:</b> Population comparisons of cardiometabolic risk should report treated and untreated blood pressure separately before attributing area differences to local conditions.",
]
HIGHLIGHTS = [
f"Elevated blood pressure at screening varied modestly across {N['n_districts']} Korean districts",
"Its national rise was consistent with a growing treated component",
"Deprivation, obesity and sports facilities accounted for little of its variation",
"Area comparisons should separate treated from untreated blood pressure",
]

SKEYS = ["checks", "national", "sexage", "chars", "moran", "hotcold", "vpci", "forced", "log1p", "rmoran", "struct", "period", "interact", "alt", "comp", "further", "all15", "extra", "region", "waicse", "ofr", "mk", "gatesens"]
def _iter_text():
    for p in INTRO: yield p
    for x in METHODS: yield from x[1:]
    for x in RESULTS: yield from x[1:]
    for p in DISCUSSION + CONCLUSION: yield p
_order = []
for _t in _iter_text():
    for _k in re.findall(r"§(\w+)§", _t):
        assert _k in SKEYS, _k
        if _k not in _order: _order.append(_k)
_order += [k for k in SKEYS if k not in _order]
SNUM = {k: i + 1 for i, k in enumerate(_order)}
def S(t): return re.sub(r"§(\w+)§", lambda m: f"S{SNUM[m.group(1)]}", t)
INTRO = [S(p) for p in INTRO]; METHODS = [tuple([x[0]] + [S(p) for p in x[1:]]) for x in METHODS]; RESULTS = [tuple([x[0]] + [S(p) for p in x[1:]]) for x in RESULTS]
DISCUSSION = [S(p) for p in DISCUSSION]; CONCLUSION = [S(p) for p in CONCLUSION]
