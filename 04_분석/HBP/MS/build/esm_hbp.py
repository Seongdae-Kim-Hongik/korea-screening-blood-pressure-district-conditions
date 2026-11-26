import os, json, re
import pandas as pd
from build_hbp import TX, put_table, OUT, N, to_pdf, TITLE, th
import content_hbp as C
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.abspath(os.path.join(HERE, "..", "..")); from rroot_hbp import ap as _ap, RESULTS_ROOT as _RR; RS = _ap("results_std3")
VARS = {"walking_rate": "ext__walking_rate", "moderate_pa_rate": "moderate_pa_rate", "public_sport_fac": "ext__public_sport_fac_per100k", "village_sport_fac": "ext__village_sport_fac_per100k",
        "obesity_rate": "obesity_rate", "high_risk_drinking": "ext__high_risk_drinking", "smoking_rate": "ext__smoking_rate", "screening_uptake": "ext__screening_uptake",
        "im_specialists": "im_specialists_per_100k", "basic_livelihood_rate": "basic_livelihood_rate", "urban_population_share": "urban_population_share", "physicians_per_1000": "physicians_per_1000",
        "sex_ratio": "sex_ratio", "fiscal_independence": "fiscal_independence", "pop80_share": "pop80_share"}
LAB = {"walking_rate": "Walking rate", "moderate_pa_rate": "Moderate-to-vigorous physical activity", "public_sport_fac": "Public sports facilities", "village_sport_fac": "Village sports facilities",
       "obesity_rate": "Obesity", "high_risk_drinking": "High-risk drinking", "smoking_rate": "Current smoking", "screening_uptake": "Screening uptake", "im_specialists": "Internal medicine specialists",
       "basic_livelihood_rate": "Public assistance recipients", "urban_population_share": "Urban population share", "physicians_per_1000": "Physicians", "sex_ratio": "Sex ratio",
       "fiscal_independence": "Fiscal autonomy", "pop80_share": "Aged 80 years or older"}
KEY4 = [("basic_livelihood_rate", "Public assistance"), ("obesity_rate", "Obesity"), ("public_sport_fac", "Sports facilities"), ("walking_rate", "Walking rate")]
f3 = lambda r: f"{r[0]:.3f} ({r[1]:.3f}-{r[2]:.3f})" if r else "–"
def row(d, c):
    x = d[d["cov"].astype(str) == c]
    return f3([float(x.IRR.iloc[0]), float(x.lo.iloc[0]), float(x.hi.iloc[0])]) if len(x) and pd.notna(x.IRR.iloc[0]) else "fit failed"
def rd(f, v="std3"): return pd.read_csv(_ap(f"results_{v}", f))
SN = C.SNUM; T = lambda k: f"Table S{SN[k]}"
G = N["gate"]; GN = pd.read_csv(os.path.join(B, "results_gate", "S0_judgement_national.csv")); GF = GN[GN.sex == "F"].set_index("year").pct_flagged_hbp
assert abs(GF[2018] - G["f2018"]) < 0.01

S1 = [("Physical activity", [("Walking rate", "Adults walking at least 30 minutes on at least 5 days a week, age-standardized, %", "Community Health Survey", "−"),
      ("Moderate-to-vigorous physical activity", "Adults meeting moderate or vigorous physical activity criteria, age-standardized, %", "Community Health Survey", "−"),
      ("Public sports facilities", "Public sports facilities per 100,000 residents", "National public sports facility register", "−"),
      ("Village sports facilities", "Village (neighborhood) sports facilities per 100,000 residents; shifted or duplicated 2019-2023 rows corrected (Table " + f"S{SN['checks']})", "National public sports facility register", "−")]),
      ("Blood pressure risk behavior", [("Obesity", "Adults with self-reported body mass index of 25 kg/m² or more, age-standardized, %; not surveyed in 2019 (district mean of other years)", "Community Health Survey", "+"),
      ("High-risk drinking", "Adults drinking 7 or more standard drinks (women 5) at least twice a week, age-standardized, %", "Community Health Survey", "+"),
      ("Current smoking", "Adults currently smoking cigarettes, age-standardized, %", "Community Health Survey", "+")]),
      ("Deprivation and care reach", [("Screening uptake", "First-stage general health screening attendees as a share of those invited, %", "National Health Insurance Service via KOSIS", "−"),
      ("Internal medicine specialists", "Internal medicine specialists per 100,000 residents", "Health Insurance Review and Assessment Service", "+"),
      ("Public assistance recipients", "Basic livelihood security recipients per 100 residents (official welfare statistics)", "Ministry of Health and Welfare (Bokjiro and KOSIS)", "+")]),
      ("Fixed adjustment", [("Urban population share", "Residents in urban zones, % of residents", "Ministry of Land via KOSIS", "–"),
      ("Physicians", "Physicians working in medical institutions per 1,000 residents", "KOSIS e-local indicators", "–"),
      ("Sex ratio", "Men per 100 women", "Resident registration", "–"),
      ("Fiscal autonomy", "Fiscal autonomy ratio of the local government, %", "Ministry of the Interior and Safety via KOSIS", "–"),
      ("Aged 80 years or older", "Residents aged 80 years or older, % of residents", "Resident registration", "–")]),
      ("Negative control", [("Hit-and-run crashes", "Hit-and-run crashes per 100 traffic crashes", "KOSIS e-local indicators", "none"),
      ("Traffic culture index", "Traffic culture index score", "Korea Transportation Safety Authority via KOSIS", "none"),
      ("Fires", "Fires per 10,000 residents", "National Fire Agency via KOSIS", "none")])]
def t_chars():
    rows = []
    for i, (g, its) in enumerate(S1):
        if i: rows.append(["__SP__", "", "", "", ""])
        rows.append(["__H__", g])
        rows += [[f"  {a}", b, c, d, (lambda x: f"{x[0]} {sref_cite(x[1])}" if x[1] else x[0])(BASIS[a]) if a in BASIS else "–"] for a, b, c, d in its]
    return (f"{T('chars')}. District characteristics, definitions, sources, and expected direction", ["Characteristic", "Definition", "Source", "Expected", "Basis for expected direction"], rows,
            "Expected direction for the elevated blood pressure criterion (−, lower; +, higher; –, fixed adjustment; none, negative control), set and hashed before modeling. Bracketed numbers refer to the References for the supplementary material. All characteristics were standardized to 1 standard deviation of district-years. KOSIS, Korean Statistical Information Service.")
def t_checks():
    XF = json.load(open(os.path.join(RS, "S41_extreme_flags.json"))); nx = sum(XF.values())
    rows = [["Panel", f"{th(N['n_rows'])} district-years = {N['n_districts']} districts × 6 years (2019-2024); unique keys; no missing outcome, expected count, or covariate; no year with all-zero values; smallest district-year count {int(C._P.cases.min()):,}"],
            ["Outcome", "Examinees meeting the elevated blood pressure criterion of the metabolic syndrome (KOSIS DT_35007_N138), defined as systolic ≥130 mm Hg, diastolic ≥85 mm Hg, or antihypertensive treatment; cities with general districts summed from district rows"],
            ["Sejong", "Reported only at the province level; included as 1 district from province-level rows (all years)"],
            ["Denominator", "Examinees in the same table by sex (DT_35007_N138); outcome is prevalence conditional on attending screening"],
            ["Expected counts", "2 sexes × 15 age groups (19 or younger, 13 five-year groups to 80-84, 85 or older); national rates from DT_35007_N139; district examinee age structure from resident population × national age-specific screening rates, rescaled to observed examinees by sex; district totals equal national totals in every year"],
            ["Criterion check", f"Across provinces, share meeting the criterion vs share with systolic ≥130 mm Hg (DT_35007_N062), r = {G['r_min']:.2f}-{G['r_max']:.2f} by year (2018 excluded); national ratio of the 2 shares {G['ratio2013']:.2f} (2013) to {G['ratio2024']:.2f} (2024); measured systolic ≥130 mm Hg {G['sbp_min']:.1f}%-{G['sbp_max']:.1f}%"],
            ["2018", f"Table covered {G['exam2018_m']:.1f} million examinees ({100*G['share2018']:.0f}% of those with measured blood pressure); share meeting the criterion among women {G['f2018']:.1f}% (2017, {GF[2017]:.1f}%; 2019, {GF[2019]:.1f}%); excluded from the main and 2013-2017 analyses, included in the 2013-2024 sensitivity analysis"],
            ["Population", "Resident registration by sex and 5-year age group; 2023 Changwon total corrected to 1,009,038; Gunwi linked as 1 district across its 2023 transfer to Daegu"],
            ["Cross-check", "Outcome, denominator, public assistance, and 11 further modeled characteristics (walking, moderate-to-vigorous activity, obesity, high-risk drinking, smoking, screening uptake, public sports facilities, urban population share, physicians, sex ratio, fiscal autonomy) matched a reference district database cell by cell; internal medicine specialists and the share aged 80 years or older were not compared cell by cell"],
            ["Village sports facilities", "In the published facility tables, rows were shifted, transposed, or duplicated for some districts in 2019-2023 (for example, Gunwi 2023 combined the rows of 2 other districts); 42 district-years were reassigned by matching facility counts and areas with adjacent years or set to missing and interpolated within districts; 4 further district-years at a sustained level shift were interpolated within districts"],
            ["Imputation", f"Obesity not surveyed in 2019, replaced by the district mean of other years (229 district-years); public assistance taken directly from official welfare statistics (no imputation), replacing a source series that had collapsed in 2021-2023 ({N['pa_fix']['collapse_cells']} district-years in {N['pa_fix']['collapse_cities']} cities, values below 20% of the 2020 and 2024 mean); {N['pa_fix']['diff_cells']} of {th(N['n_rows'])} district-years differed from that series"],
            ["Extreme values", f"Threshold of more than 5 interquartile ranges beyond the yearly quartiles; {nx} district-year values flagged ({', '.join(f'{LAB[k]} {v}' for k, v in ((k2, XF[c]) for k2, c in VARS.items() if c in XF) if v)}); kept in the principal model and replaced by within-district interpolation in a sensitivity analysis (Table S{SN['further']})"],
            ["Covariate sets", "Sets, directions, and model rules fixed and hashed (SHA-256) before any model with the characteristics was fitted"],
            ["Automated data gates (run after model fitting)", f"Data gate (years with all-zero or constant values, year R² ≥ 0.8, yearly means differing 2-fold, rates above 100), 22 warnings, all explained by standardized columns, the period indicator, or the definition of the sex ratio; no correction. Panel gate (complete grid; missing, non-finite, or non-positive population, expected count, and examinee values; 1.3-fold year-to-year jumps in the positive denominator columns; population changes above 10%; area within ±5% of the map; repeated values over consecutive years), {N['n_districts']} × 6 grid complete, no failures; 3 districts with population increases above 10% and unchanged area kept as real growth; repeated values were true ceilings (urban share 100%) or published values. Separately, a cell screen counted values below 1/{N['pa_fix']['adj_k']} or above {N['pa_fix']['adj_k']} times the adjacent-year mean in the 15 modeled variables ({N['pa_fix']['adj_cells']} district-years, kept). Thresholds varied in Table S{SN['gatesens']}"]]
    return (f"{T('checks')}. Data checks", ["Item", "Result"], rows, "KOSIS, Korean Statistical Information Service; DT_35007_N…, KOSIS table identifiers of the national health screening statistics; R², coefficient of determination.")
def t_national():
    GG = GN[GN.year >= 2013]; rows = []; S22 = pd.read_csv(os.path.join(B, "results_std3_extra", "S22_table1_rates.csv"), encoding="utf-8-sig").set_index("period"); s0 = S22.loc["2019-2024"]
    for y in sorted(GG.year.unique()):
        g = GG[GG.year == y].set_index("sex")
        k = f"{y}-{y}"; asr = f"{S22.loc[k, 'age_sex_standardised_rate_per_100']:.1f}" if k in S22.index else "–"
        if k in S22.index: assert abs(S22.loc[k, "crude_rate_per_100"] - g.loc["T", "pct_flagged_hbp"]) < 0.05, (y, S22.loc[k, "crude_rate_per_100"], g.loc["T", "pct_flagged_hbp"])
        rows.append([str(y)] + [f"{g.loc[s, 'pct_flagged_hbp']:.1f}" for s in ("M", "F", "T")] + [asr, f"{g.loc['T', 'pct_sbp130']:.1f}", f"{g.loc['T', 'pct_dbp90']:.1f}", f"{g.loc['T', 'ratio_flag_to_sbp130']:.2f}", f"{g.loc['T', 'metab_examinees']/1e6:.1f}"])
    return (f"{T('national')}. Elevated blood pressure criterion and measured blood pressure, national, 2013-2024", ["Year", "Criterion, men, %", "Criterion, women, %", "Criterion, total, %", "Criterion, age-standardized, %", "Systolic ≥130, %", "Diastolic ≥90, %", "Ratio criterion/ systolic ≥130", "Examinees in table, million"], rows,
            f"Crude shares except the age-standardized column, which is directly standardized for sex and 15 age groups to all examinees in 2019-2024 (shown for 2019-2024). District crude shares in 2019-2024, median {s0.district_crude_rate_median:.1f}% (10th-90th percentile {s0.district_crude_rate_p10:.1f}%-{s0.district_crude_rate_p90:.1f}%). Criterion shares from DT_35007_N139; measured distributions from DT_35007_N063 and DT_35007_N061 (diastolic bands do not separate 85 mm Hg). In 2018 the metabolic syndrome table covered a partial sample of examinees. " + f"Mann-Kendall trend over 2013-2024 excluding 2018 ({N['r2']['mk_crit']['n']} years), criterion total <i>τ</i> = {N['r2']['mk_crit']['tau']:.2f} (<i>P</i> {'< 0.001' if N['r2']['mk_crit']['p'] < 0.001 else '= ' + format(N['r2']['mk_crit']['p'], '.3f')}); systolic ≥130 <i>τ</i> = {N['r2']['mk_sbp']['tau']:.2f} (<i>P</i> = {N['r2']['mk_sbp']['p']:.3f}).")
def t_moran():
    M = pd.read_csv(os.path.join(RS, "S11b_moran_yearly_EB.csv"))
    rows = [[str(int(r.year)), f"{r.moran_I:.3f}", f"{r.p_perm:.3f}"] for _, r in M.iterrows()]
    rows.append(["__H__", "Trend and ranking"])
    rows += [["  Mann-Kendall trend of yearly Moran's <i>I</i>", f"<i>τ</i> = {C.MORAN_TAU:.3f}", f"{C.MORAN_TAU_P:.3f}"], ["  Kendall's <i>W</i> of yearly district ranks", f"{N['kendall_w']:.2f}", "–"], ["  Spearman <i>ρ</i>, district ratio 2019 vs 2024", f"{N['rho_2019_2024']:.2f}", "–"]]
    return (f"{T('moran')}. Yearly spatial autocorrelation and stability of the district ratio, 2019-2024", ["Year or measure", "Moran's <i>I</i> or statistic", "<i>P</i>"], rows,
            "Moran's <i>I</i> of the yearly empirical Bayes-smoothed standardized ratio on the 593-pair contact graph; <i>P</i>, 1-sided (upper-tail) permutation <i>P</i> value from 999 permutations. Trend, Kendall's <i>τ</i> between year and the 6 yearly values (Mann-Kendall test). Kendall's <i>W</i>, coefficient of concordance of yearly ranks; <i>ρ</i>, Spearman rank correlation.")
ROM = {"서울시용산구": "Yongsan-gu", "서울시성동구": "Seongdong-gu", "서울시관악구": "Gwanak-gu", "서울시서초구": "Seocho-gu", "서울시강남구": "Gangnam-gu", "부산시서구": "Seo-gu", "부산시동구": "Dong-gu",
       "부산시부산진구": "Busanjin-gu", "부산시동래구": "Dongnae-gu", "부산시남구": "Nam-gu", "부산시북구": "Buk-gu", "부산시해운대구": "Haeundae-gu", "부산시사하구": "Saha-gu", "부산시금정구": "Geumjeong-gu",
       "부산시강서구": "Gangseo-gu", "부산시연제구": "Yeonje-gu", "부산시수영구": "Suyeong-gu", "부산시사상구": "Sasang-gu", "부산시기장군": "Gijang-gun", "대구시중구": "Jung-gu", "광주시동구": "Dong-gu",
       "광주시서구": "Seo-gu", "광주시남구": "Nam-gu", "광주시북구": "Buk-gu", "광주시광산구": "Gwangsan-gu", "경기도과천시": "Gwacheon", "경기도양주시": "Yangju", "경기도포천시": "Pocheon", "경기도여주시": "Yeoju",
       "경기도양평군": "Yangpyeong-gun", "경기도연천군": "Yeoncheon-gun", "경기도성남시": "Seongnam", "강원도원주시": "Wonju", "강원도강릉시": "Gangneung", "강원도동해시": "Donghae", "강원도태백시": "Taebaek",
       "강원도삼척시": "Samcheok", "강원도홍천군": "Hongcheon-gun", "강원도횡성군": "Hoengseong-gun", "강원도영월군": "Yeongwol-gun", "강원도평창군": "Pyeongchang-gun", "강원도정선군": "Jeongseon-gun",
       "충청북도충주시": "Chungju", "충청북도제천시": "Jecheon", "충청북도음성군": "Eumseong-gun", "충청남도공주시": "Gongju", "충청남도보령시": "Boryeong", "충청남도아산시": "Asan", "충청남도서산시": "Seosan",
       "충청남도부여군": "Buyeo-gun", "충청남도서천군": "Seocheon-gun", "충청남도청양군": "Cheongyang-gun", "충청남도홍성군": "Hongseong-gun", "충청남도예산군": "Yesan-gun", "경상북도문경시": "Mungyeong",
       "경상북도봉화군": "Bonghwa-gun", "경상북도울진군": "Uljin-gun", "경상남도진주시": "Jinju", "경상남도김해시": "Gimhae", "경상남도밀양시": "Miryang", "경상남도양산시": "Yangsan", "경상남도의령군": "Uiryeong-gun",
       "경상남도함안군": "Haman-gun", "경상남도창녕군": "Changnyeong-gun", "경상남도고성군": "Goseong-gun", "경상남도창원시": "Changwon"}
SIDO = {"서울시": "Seoul", "부산시": "Busan", "대구시": "Daegu", "광주시": "Gwangju", "경기도": "Gyeonggi", "강원도": "Gangwon", "충청북도": "Chungbuk", "충청남도": "Chungnam", "경상북도": "Gyeongbuk", "경상남도": "Gyeongnam"}
def t_hotcold():
    import unicodedata
    GI = pd.read_csv(os.path.join(HERE, "gi_hbp.csv")); GI["fbd_region"] = GI.fbd_region.map(lambda s: unicodedata.normalize("NFC", s))
    QB = pd.read_csv(os.path.join(B, "results_std3_extra2", "D169b_gi_hbp_BH.csv"), encoding="utf-8-sig"); QB["fbd_region"] = QB.fbd_region.map(lambda s: unicodedata.normalize("NFC", s))
    GI = GI.merge(QB[["fbd_region", "q_BH", "cls_BH"]], on="fbd_region", validate="one_to_one"); H = GI[GI.cls.isin(["hot", "cold"])].copy(); XB = N["x2_gibh"]
    assert ((H.cls_BH == H.cls) | (H.cls_BH == "other")).all() and (GI[GI.cls == "other"].cls_BH == "other").all() and ((H.cls == "hot") & (H.cls_BH == "hot")).sum() == XB["hot"] and ((H.cls == "cold") & (H.cls_BH == "cold")).sum() == XB["cold"]
    assert set(H.fbd_region) <= set(ROM), set(H.fbd_region) - set(ROM)
    H["sido"] = H.fbd_region.map(lambda s: next(v for k, v in SIDO.items() if s.startswith(k))); H["typ"] = H.fbd_region.map(lambda s: {"구": "gu", "군": "gun", "시": "si"}[s[-1]])
    assert (H[H.cls == "hot"].sido.value_counts().to_dict() == N["gi_hot_sido"]) and (H[H.cls == "cold"].sido.value_counts().to_dict() == N["gi_cold_sido"])
    assert (H[H.cls == "hot"].typ.value_counts().get("gun", 0), H[H.cls == "hot"].typ.value_counts().get("si", 0)) == (N["gi_hot_gun"], N["gi_hot_si"])
    rows = []
    for cl, lab in (("hot", "Hot spots"), ("cold", "Cold spots")):
        rows.append(["__H__", f"{lab} (n = {int((H.cls == cl).sum())})"])
        for _, r in H[H.cls == cl].sort_values(["sido", "z"], ascending=[True, cl == "cold"]).iterrows():
            rows.append([f"  {ROM[r.fbd_region]}", r.sido, r.typ, f"{r.SIR:.2f}", f"{r.z:.2f}", ("<0.001" if r.p < 0.001 else f"{r.p:.3f}") + " (" + ("<0.001" if r.q_BH < 0.001 else f"{r.q_BH:.3f}") + ")" + (CR_A if r.cls_BH == r.cls else "")])
    return (f"{T('hotcold')}. Getis-Ord Gi* hot and cold spots of the 6-year standardized ratio, 2019-2024", ["District", "Province", "Type", "SIR", "Gi* <i>z</i>", "<i>P</i> (BH <i>q</i>)"], rows,
            f"Getis-Ord Gi* on the 593-pair contact graph including each district itself (row-standardized weights); hot spot, <i>z</i> > 0 and <i>P</i> < 0.05; cold spot, <i>z</i> < 0 and <i>P</i> < 0.05; 2-sided normal <i>P</i> without correction for multiple testing (exploratory). <sup>a</sup>Remained a hot or cold spot after Benjamini-Hochberg correction across the 229 districts (<i>q</i> < 0.05, post hoc): {XB['hot']} of {N['gi_hot']} hot and {XB['cold']} of {N['gi_cold']} cold spots, none in the opposite direction and none outside the uncorrected sets; the largest <i>q</i> among uncorrected hot and cold spots was {XB['qmax_hot']:.3f} and {XB['qmax_cold']:.3f}. Hot spots comprised {N['gi_hot_gun']} gun and {N['gi_hot_si']} si districts and no gu, and cold spots {N['gi_cold_gu']} gu, {N['gi_cold_si']} si, and {N['gi_cold_gun']} gun districts. By size, {N['r2']['sir_ge110']} districts had a 6-year ratio of 1.10 or higher ({N['r2']['sir_ge110_hot']} of them hot spots) and {N['r2']['sir_lt090']} below 0.90 ({N['r2']['sir_lt090_cold']} of them cold spots). A district can be a hot spot with a ratio below 1 when its neighbors have high ratios. BH, Benjamini-Hochberg; Gi*, Getis-Ord local statistic; SIR, 6-year standardized ratio; <i>z</i>, standardized Gi* score; si, city; gun, county; gu, urban district.")
def t_rmoran():
    M = pd.read_csv(os.path.join(RS, "S50_resid_moran_by_spec.csv")); L = {"principal": "Principal model (refit)", "forced_only": "Fixed adjustments only", "parsimonious": "Parsimonious model (subset-stable characteristics)", "no_spatial": "No district effect", "iid_district": "Independent district effect only", "icar_district": "ICAR district effect", "typeI_interaction": "Knorr-Held type I interaction"}
    rows = [[L.get(r.spec, r.spec), str(int(r.n_cov)), "–" if r.spec == "typeI_interaction" else f"{r.WAIC:,.1f}", f"{r.resid_moran_I:.3f}", f"{max(r.p_perm, 0.001):.3f}"] for _, r in M.iterrows()]
    return (f"{T('rmoran')}. Residual spatial autocorrelation by model specification", ["Specification", "Terms, n", "WAIC", "Residual Moran's <i>I</i>", "<i>P</i>"], rows,
            f"Moran's <i>I</i> of district-mean Pearson residuals on the 593-pair contact graph; 2-sided <i>P</i> from 999 permutations, computed as (b + 1)/(999 + 1) with b permutations at least as extreme, so 0.001 is the smallest attainable value; expected <i>I</i> under no autocorrelation {M.expected_I.iloc[0]:.4f}. The Knorr-Held type I WAIC is not shown because its observation-level interaction makes it not comparable with the other WAICs. The parsimonious model was chosen after the principal results (post hoc). WAICs and permutation <i>P</i> values come from a refit that saved residuals (fixed permutation seed), so they differ slightly from the principal fit (WAIC {N['waic_main']:,.1f}; <i>P</i> ≈ {N['resid_moran2'][2]:.2f}) and from other refits. ICAR, intrinsic conditional autoregressive; WAIC, widely applicable information criterion.")
SPECS1 = [("Principal model", "S3_main_IRR.csv", "std3"), ("Knorr-Held type I", "S9_typeI_IRR.csv", "std3"), ("Knorr-Held type II", "S43_part_KH_typeII.csv", "std3"),
          ("Knorr-Held type III", "S43_part_KH_typeIII.csv", "std3"), ("Knorr-Held type IV", "S43_part_KH_typeIV.csv", "std3"), ("Spatial+", "S41_part_D1_spatial_plus.csv", "std3"),
          ("Restricted spatial regression", "S43_part_RSR.csv", "std3"),
          ("Province-by-year effects", "S41_part_C4_sido_year_iid.csv", "std3"), ("Characteristics lagged 1 year", "S41_part_E1_lag1.csv", "std3"), ("Characteristics lagged 2 years", "S41_part_E2_lag2.csv", "std3"),
          ("Second-order random-walk year effect", "S41_part_C2_rw2_year.csv", "std3"), ("Poisson-lognormal likelihood", "S41_part_C1_poisson_lognormal.csv", "std3")]
SPECS2 = [("ICAR district effect", "S43_part_icar_besag.csv", "std3"), ("Independent district effect only", "S43_part_iid_only.csv", "std3"), ("No district effect", "S43_part_no_spatial.csv", "std3"),
          ("Queen contiguity graph (577 pairs)", "S3_main_IRR.csv", "s577"), ("Without the age-80 adjustment", "S3_main_IRR.csv", "s2"), ("Unstandardized expected counts", "S3_main_IRR.csv", "sc"),
          ("Population-based expected counts", "S3_main_IRR.csv", "sp"), ("2013-2017", "S3_main_IRR.csv", "aux"), ("2013-2024 including 2018", "S3_main_IRR.csv", "full")]
def waic_of(lab, d, v):
    if lab == "Knorr-Held type I": return "–"
    w = d.WAIC.iloc[0] if "WAIC" in d else (N["waic_main"] if v == "std3" else N[v + "_fit"]["waic"])
    try: return f"{float(w):,.1f}"
    except Exception: return "–"
def t_spec(specs, key, ttl):
    rows = []
    for lab, f, v in specs:
        p = _ap(f"results_{v}", f)
        if not os.path.exists(p): rows.append([lab, "not run"] + ["–"] * len(KEY4)); continue
        d = pd.read_csv(p); rows.append([lab, waic_of(lab, d, v)] + [row(d, VARS[k]) for k, _ in KEY4])
    return (f"{T(key)}. {ttl}", ["Specification", "WAIC"] + [l for _, l in KEY4], rows,
            f"Rate ratios per 1 standard deviation (95% credible interval). Each row changes 1 element of the principal model. Credibility uses unrounded limits, so an upper limit shown as 1.000 can be credible. Rows show the 4 characteristics discussed in the text; all 15 terms for every specification are in Table S{SN['all15']}, and further analyses run by the archived code are in Table S{SN['further']}. "
            + ("Standard errors of the WAIC differences between the principal model and Knorr-Held types are in Table S" + str(SN["waicse"]) + ". " if key == "struct" else "") + "WAICs are comparable only among models fitted to the same data (lagged models and other periods use different years); the Knorr-Held type I WAIC is not shown because its observation-level interaction makes it not comparable, and the lowest WAIC is taken among types II-IV. Knorr-Held type IV was refitted with the initial log precision set to 0 after the default fit failed. ICAR, intrinsic conditional autoregressive; WAIC, widely applicable information criterion.")
def t_comp():
    rows = [["__H__", "Comparison outcomes (principal model refitted; comparison only)"]]
    for k, l in KEY4 + [("im_specialists", "Internal medicine specialists"), ("screening_uptake", "Screening uptake")]:
        rows.append([f"  {l}", f3(N["main"][k]), f3(N["nco"].get(f"HTNTC|{k}")), f3(N["nco"].get(f"UNDXHC|{k}"))])
    rows.append(["__H__", "Negative-control exposures (principal model)"])
    for k, l in (("hit_and_run_rate", "Hit-and-run crashes"), ("traffic_culture_index", "Traffic culture index"), ("fires_per_10000", "Fires")): rows.append([f"  {l}", f3(N["nc"][k]), "–", "–"])
    rows.append(["__H__", "Likelihoods, separate refit (WAIC; public assistance and sports facility estimates)"])
    for fam, lab, eff in (("poisson", "Poisson", "RR"), ("nbinomial", "Negative binomial, separate refit", "RR"), ("binomial", "Binomial", "OR"), ("betabinomial", "Beta-binomial", "OR"), ("binomial_olre", "Binomial with observation-level effect", "OR")):
        c = N["lik5c"].get(f"{fam}|basic_livelihood_rate")
        rows.append([f"  {lab}", f"{N['lik5'][fam]:,.1f}", f"{eff} {f3(c)}", f"{eff} {f3(N['lik5c'].get(fam + '|ext__public_sport_fac_per100k'))}"])
    rows.append(["__H__", "E-values (CrI limit)"])
    for k, l in KEY4[:3]: rows.append([f"  {l}", f"{N['evalue'][k][0]:.2f} ({N['evalue'][k][1]:.2f})", "–", "–"])
    return (f"{T('comp')}. Comparison outcomes, negative-control exposures, likelihoods, and E-values", ["Item", "Elevated blood pressure (or WAIC)", "Treated hypertension (or public assistance)", "Suspected hypertension (or sports facilities)"], rows,
            f"Comparison-outcome rows give rate ratios per 1 standard deviation (95% CrI) for the elevated blood pressure criterion, examinees already treated for hypertension, and examinees newly suspected of hypertension (systolic ≥140 or diastolic ≥90 mm Hg without treatment), each standardized for sex and age. "
            f"The likelihood comparison is a separate refit of the principal specification; its negative binomial WAIC ({N['lik5']['nbinomial']:,.1f}) equals that of 2 further refits and of the principal fit. "
            "Credibility uses unrounded limits, so a limit shown as 1.000 can be credible. Negative controls and E-values are plotted in Figs. S3 and S4. E-value: minimum strength of association, on the risk ratio scale, that an unmeasured confounder would need with both the characteristic and the outcome to explain away the association. CrI, credible interval; OR, odds ratio; RR, rate (prevalence) ratio; WAIC, widely applicable information criterion.")
def t_period():
    W = pd.read_csv(os.path.join(RS, "S4_window_IRR.csv")); M = pd.read_csv(os.path.join(RS, "S3_main_IRR.csv"))
    rows = [[LAB[k], row(M, c), row(W[W.window == "W1_2019-21"], c), row(W[W.window == "W2_2022-24"], c)] for k, c in VARS.items()]
    return (f"{T('period')}. Principal model by period, rate ratios per 1 standard deviation (95% CrI)", ["Characteristic", "2019-2024", "2019-2021", "2022-2024"], rows,
            "The 2 equal 3-year periods were set before modeling and do not cross the 2018 partial table. Credibility uses unrounded limits, so a limit shown as 1.000 can be credible. CrI, credible interval.")
def t_interact():
    I = pd.read_csv(os.path.join(RS, "S4_interaction.csv")); lab = {v: LAB[k] for k, v in VARS.items()}
    rows = [[lab[r["cov"]], f3([r.IRR_ratio, r.lo, r.hi]) + (CR_A if r.cred else "")] for _, r in I.iterrows()]
    return (f"{T('interact')}. Period-by-characteristic interactions, 2022-2024 vs 2019-2021", ["Characteristic", "Ratio of rate ratios (95% CrI)"], rows,
            f"Principal model with an interaction between each characteristic and the 2022-2024 period (WAIC {I.WAIC.iloc[0]:,.1f}); a ratio below 1 means a lower rate ratio in 2022-2024. <sup>a</sup>Credible; credibility uses unrounded limits, so a limit shown as 1.000 can be credible. CrI, credible interval.")
FURTHER = ([(f"Without province {c}", f"S41_part_F1_drop_sido_{c}.csv") for c in ("11", "21", "22", "23", "24", "25", "26", "29", "31", "32", "33", "34", "35", "36", "37", "38", "39")] +
           [(f"Without {y}", f"S41_part_F2_drop_year_{y}.csv") for y in range(2019, 2025)] +
           [("Even years only", "S41_part_H4_even_years.csv"), ("Odd years only", "S41_part_H4_odd_years.csv"), ("Unlagged, 2020-2024 (lag-1 years)", "S41_part_E0_nolag_from2020.csv"), ("Unlagged, 2021-2024 (lag-2 years)", "S41_part_E0_nolag_from2021.csv"),
            ("First-order autoregressive year effect", "S41_part_C3_ar1_year.csv"), ("Smooth terms for fixed adjustments", "S41_part_B3_smooth_forced.csv"), ("Extreme values interpolated", "S41_part_F3_extreme_R7.csv"),
            ("Survey rates as 3-year moving averages", "S41_part_G1_kchs_ma3.csv"), ("k-nearest-neighbor graph, k = 3", "S43_part_knn3.csv"), ("k-nearest-neighbor graph, k = 4", "S43_part_knn4.csv"), ("k-nearest-neighbor graph, k = 5", "S43_part_knn5.csv"),
            ("Prior on mixing parameter neutral", "S43_part_pc_phi_flat.csv"), ("Prior on district SD relaxed (A)", "S43_part_pc_relaxA.csv"), ("Prior on district SD relaxed (B)", "S43_part_pc_relaxB.csv"),
            ("Principal model, queen graph refit", "S43_part_main_queen.csv")])
PROV = {"11": "Seoul", "21": "Busan", "22": "Daegu", "23": "Incheon", "24": "Gwangju", "25": "Daejeon", "26": "Ulsan", "29": "Sejong", "31": "Gyeonggi", "32": "Gangwon", "33": "Chungbuk", "34": "Chungnam", "35": "Jeonbuk", "36": "Jeonnam", "37": "Gyeongbuk", "38": "Gyeongnam", "39": "Jeju"}
def t_further():
    rows = []
    for lab, f in FURTHER:
        d = pd.read_csv(os.path.join(RS, f)); m = re.match(r"Without province (\d+)", lab); lab = f"Without {PROV[m.group(1)]}" if m else lab
        rows.append([lab, f"{d.WAIC.iloc[0]:,.1f}", str(int(d.n_obs.iloc[0]))] + [row(d, VARS[k]) for k, _ in KEY4])
    NZ = pd.read_csv(os.path.join(RS, "S41_noise_rubin.csv")).set_index("cov")
    rows.append(["Perturbation of imputed 2019 obesity (pooled)", "–", str(N["n_rows"])] + [f3([NZ.loc[VARS[k], c] for c in ('IRR_pooled', 'lo', 'hi')]) for k, _ in KEY4])
    NCR = "; ".join(f"{l} {int(NZ.loc[VARS[k], 'n_cred'])}" for k, l in KEY4)
    O = pd.read_csv(os.path.join(RS, "S41_oos2024.csv")).iloc[0]; PP = pd.read_csv(os.path.join(RS, "S42_ppc.csv")).iloc[0]
    foot = (f"Rate ratios per 1 standard deviation (95% credible interval); credibility uses unrounded limits. Model checks: 2024 counts withheld and predicted from 2019-2023, 95% interval coverage {100*O.coverage95:.1f}% of {int(O.n)} districts, median absolute percentage error {O.median_abs_pct_error:.1f}%; "
            f"posterior predictive check with {int(PP.n_samples)} draws, 95% interval coverage {100*PP.coverage95:.1f}% of {int(PP.n_obs):,} district-years. Perturbation replicates added normal noise with the within-district standard deviation of the observed years to the {int(json.load(open(os.path.join(RS, 'S41_imputed_cells.json')))['obesity_rate'])} imputed obesity values and were pooled with Rubin's rules; replicates with a credible association out of {int(NZ.loc[VARS['obesity_rate'], 'm'])}: {NCR}. Replicates are plotted in Fig. S5. WAICs are comparable only among models fitted to the same data. SD, standard deviation; WAIC, widely applicable information criterion.")
    return (f"{T('further')}. Further analyses run by the archived code", ["Specification", "WAIC", "District-years, n"] + [l for _, l in KEY4], rows, foot)
def t_all15(part, specs):
    cols = []
    for lab, f, v in specs:
        p = _ap(f"results_{v}", f); cols.append((lab, pd.read_csv(p) if os.path.exists(p) else None))
    rows = [[f"  {LAB[k]}" if False else LAB[k]] + [row(d, c) + (CR_A if d is not None and bool(d[d['cov'].astype(str) == c].cred.iloc[0]) else "") if d is not None and (d["cov"].astype(str) == c).any() else "–" for _, d in cols] for k, c in VARS.items()]
    return (f"{T('all15')}{part}. All 15 terms across specifications ({', '.join(l for l, _, _ in specs)})", ["Term"] + [l for l, _, _ in specs], rows,
            "Rate ratios per 1 standard deviation (95% credible interval). <sup>a</sup>Credible (unrounded interval excludes 1). –, term not in the model. ICAR, intrinsic conditional autoregressive.")
ALL = SPECS1 + SPECS2 + [("Treated hypertension (comparison)", "S41_part_H1_nco_HTNTC.csv", "std3"), ("Suspected hypertension (comparison)", "S41_part_H1_nco_UNDXHC.csv", "std3")]
def t_region():
    Rg = pd.read_csv(os.path.join(RS, "S50_region_slopes.csv")); lab = {"ext__public_sport_fac_per100k": "Public sports facilities", "obesity_rate": "Obesity", "basic_livelihood_rate": "Public assistance recipients"}
    RG = {"Capital": "Capital", "Yeongnam": "Yeongnam (southeast)", "Honam": "Honam (southwest)", "Chungcheong": "Chungcheong (central)", "Gangwon_Jeju": "Gangwon and Jeju"}
    rows = []
    for c in ("basic_livelihood_rate", "obesity_rate", "ext__public_sport_fac_per100k"):
        x = Rg[Rg.covariate == c]; rows.append(["__H__", f"{lab[c]} (nationwide RR {x.common_IRR.iloc[0]:.3f}; WAIC change {x.dWAIC_vs_common.iloc[0]:+.1f})"])
        rows += [[f"  {RG[r.region]}", str(int(r.n_district_years)), f3([r.IRR, r.lo, r.hi]) + (CR_A if r.cred else "")] for _, r in x.iterrows()]
    return (f"{T('region')}. Region-specific rate ratios of the 3 credible characteristics (post hoc)", ["Region", "District-years, n", "RR (95% CrI)"], rows,
            "Principal model with region-specific slopes for 1 characteristic at a time; WAIC change versus the nationwide slope (negative favors region-specific slopes). The principal model assumes a nationwide common coefficient. <sup>a</sup>Credible (unrounded interval excludes 1). CrI, credible interval; RR, rate ratio; WAIC, widely applicable information criterion.")
STROBE = [("1 Title and abstract", "Design (ecological panel) in abstract Methods; balanced summary in abstract", "Title page; Abstract"),
          ("2 Background/rationale", "Scientific background and rationale", "1. Introduction"), ("3 Objectives", "Objectives and hypotheses (3 groups of characteristics)", "1. Introduction, last paragraph"),
          ("4 Study design", "Ecological panel study", "2.1"), ("5 Setting", "All Korean districts, 2019-2024; dates of data", "2.1"),
          ("6 Participants", "District-years; examinees of national screening (aggregate)", "2.1; Table S" + str(SN["checks"])), ("7 Variables", "Outcome, characteristics, adjustments, negative controls, comparison outcomes", "2.1-2.3; Table S" + str(SN["chars"])),
          ("8 Data sources/measurement", "Public statistics with table identifiers", "2.1-2.2; Tables S" + str(SN["checks"]) + " and S" + str(SN["chars"])), ("9 Bias", "Denominator, standardization, spatial confounding, negative controls", "2.3; Supplementary Methods"),
          ("10 Study size", "All 229 districts (no sampling)", "2.1"), ("11 Quantitative variables", "Standardization to 1 standard deviation; expected directions", "2.2-2.3"),
          ("12 Statistical methods", "Models, sensitivity analyses, missing and imputed data", "2.3; Supplementary Methods"), ("13 Participants (results)", "District-years and examinees", "3.1; Table 1"),
          ("14 Descriptive data", "Characteristics by period", "Table 1"), ("15 Outcome data", "Counts and standardized ratios", "3.1; Fig. 1"),
          ("16 Main results", "Rate ratios with 95% credible intervals; adjustment set", "3.2; Table 2; Fig. 2"), ("17 Other analyses", "Sensitivity analyses and comparison outcomes", "3.3-3.4; Tables S" + str(SN["struct"]) + "-S" + str(max(SN.values()))),
          ("18 Key results", "Summary", "4. Discussion, first paragraph"), ("19 Limitations", "Ecological design, measurement, imputation, multiplicity", "4.5"),
          ("20 Interpretation", "Cautious interpretation, multiplicity", "4.1-4.4"), ("21 Generalizability", "Applicability", "4.4-4.5"), ("22 Funding", "Funding statement", "Funding")]
RECORD = [("RECORD 1.1-1.3", "Data type (routinely collected aggregate statistics), setting, and databases named", "Title page; 2.1; Table S" + str(SN["checks"])),
          ("RECORD 6.1-6.3", "Selection of districts and years; linkage of tables by district code", "2.1; Table S" + str(SN["checks"])),
          ("RECORD 7.1", "Codes and definitions of outcome and characteristics", "Table S" + str(SN["chars"]) + "; Table S" + str(SN["checks"])),
          ("RECORD 12.1-12.3", "Data access, cleaning, and linkage", "Table S" + str(SN["checks"]) + "; Data availability"),
          ("RECORD 13.1", "Selection of district-years (2018 excluded) and data checks", "2.1; Table S" + str(SN["checks"])),
          ("RECORD 19.1", "Limitations of routinely collected data (misclassification, approximated age structure)", "4.5"),
          ("RECORD 22.1", "Access to code and supplementary information", "Data availability")]
def t_checklist():
    rows = [["__H__", "STROBE items"]] + [[f"  {a}", b, c] for a, b, c in STROBE] + [["__H__", "RECORD extension items"]] + [[f"  {a}", b, c] for a, b, c in RECORD]
    return ("Checklist. STROBE and RECORD items and where they are reported", ["Item", "Content", "Location"], rows, "Section numbers refer to the manuscript. RECORD, REporting of studies Conducted using Observational Routinely-collected health Data; STROBE, STrengthening the Reporting of OBservational studies in Epidemiology.")

RX = os.path.join(B, "results_std3_extra"); FD = os.path.join(B, "02_민감도")
def rx(f): return pd.read_csv(os.path.join(RX, f), encoding="utf-8-sig")
AGE = {"0-19": "19 or younger", "85+": "85 or older"}
def t_sexage():
    d = rx("S21_national_sexage_rates.csv"); rows = []
    def r_(sx, ys, a):
        x = d[(d.sex == sx) & d.year.isin(ys) & (d.age_band == a)]; return 100 * x.hbp_cases.sum() / x.examinees.sum()
    for a in d.age_band.unique():
        rows.append([AGE.get(a, a)] + [f"{r_(sx, ys, a):.1f}" for sx in ("남자", "여자") for ys in ([2013], list(range(2019, 2025)), [2024])])
    W = d[d.year.between(2019, 2024)]; assert abs(100 * W.hbp_cases.sum() / W.examinees.sum() - 100 * N["T1"]["2019-2024"]["rate"]) < 0.01
    return (f"{T('sexage')}. National share of examinees meeting the elevated blood pressure criterion by sex and age group, %", ["Age group, years", "Men, 2013", "Men, 2019-2024", "Men, 2024", "Women, 2013", "Women, 2019-2024", "Women, 2024"], rows,
            "Crude shares from the national table by sex and 15 age groups (DT_35007_N139), the same rates used for the expected counts; 2019-2024 pools counts over the 6 years. District examinees by age are not published, so district age-specific shares and district age-standardized rates cannot be computed.")
EXTRA_ADDED = {"outside_care_share": "care outside the district", "clinics_per_100k": "clinics", "road_pavement_rate": "road paving"}
def t_extra():
    rows = [["__H__", "Reference (principal specification refitted in the same run)"]]; ADD = []
    m0 = rx("S43_part_WAICPT_main.csv"); rows.append(["  Principal model (same-run refit)", f"{m0.WAIC.iloc[0]:,.1f}"] + [row(m0, VARS[k]) + (CR_A if bool(m0[m0['cov'] == VARS[k]].cred.iloc[0]) else "") for k, _ in KEY4])
    grp = [("Urbanicity, road paving, and care use", C.EXTRA[:7]), ("Mixing-parameter prior", C.EXTRA[7:10]), ("Panel corrections", C.EXTRA[10:14]), ("Expected counts", C.EXTRA[14:])]
    for g, items in grp:
        rows.append(["__H__", g])
        for a, lab in items:
            d = C.XD[a]; ad = d[d.role == "added"]
            q = [f"{EXTRA_ADDED[c]} {f3([r.IRR, r.lo, r.hi])}" for c, r in zip(ad["cov"], ad.itertuples()) if c in EXTRA_ADDED]
            if ad["cov"].astype(str).str.startswith("urbQ").any(): q.insert(0, "quintiles 2-5 none credible" if not ad[ad["cov"].astype(str).str.startswith("urbQ")].cred.any() else "a quintile credible")
            rows.append([f"  {lab}", f"{d.WAIC.iloc[0]:,.1f}"] + [row(d, VARS[k]) + (CR_A if bool(d[d['cov'] == VARS[k]].cred.iloc[0]) else "") for k, _ in KEY4])
            if q: ADD.append(f"{lab[0].lower() + lab[1:]} (" + ", ".join(q) + ")")
    rows.append(["__H__", "Districts (post hoc)"]); X5 = N["x2_bound"]["irr"]
    rows.append([f"  {C.BOUND_LAB}", f"{N['x2_bound']['waic']:,.1f}<sup>b</sup>"] + [f3(X5[k]["v"]) + (CR_A if X5[k]["cred"] else "") for k, _ in KEY4])
    rows.append(["__H__", "Between- and within-district components (post hoc)"])
    for part, lab in (("between", "  Between districts (district mean)"), ("within", "  Within districts (two-way centered)")):
        rows.append([lab, "–"] + [(f3([C.BW.loc[f'{VARS[k]}__{part}', c] for c in ('IRR', 'lo', 'hi')]) + (CR_A if bool(C.BW.loc[f"{VARS[k]}__{part}", "cred"]) else "")) if f"{VARS[k]}__{part}" in C.BW.index else "–" for k, _ in KEY4])
    for part, lab in (("between", "  Between districts, per between-district SD"), ("within", "  Within districts, per within-district SD")):
        rows.append([lab, "–"] + [(f3(N["bw_sd"][k][part]["per_comp_sd"]) + (CR_A if N["bw_sd"][k][part]["cred"] else "")) if k in N["bw_sd"] else "–" for k, _ in KEY4])
    global EXTRA_ADD_TXT; EXTRA_ADD_TXT = "; ".join(ADD)
    return (f"{T('extra')}. Further sensitivity analyses", ["Specification", "WAIC"] + [l for _, l in KEY4], rows,
            "Rate ratios per 1 standard deviation (95% credible interval). <sup>a</sup>Credible (unrounded interval excludes 1). Each row changes 1 element of the principal specification; WAICs are compared with the same-run refit (20,799.5). " + f"<sup>b</sup>Gunwi-gun (moved from Gyeongbuk to Daegu, July 2023) and Bucheon-si (general districts reinstated, January 2024) set to missing in all 6 years ({th(N['x2_bound']['n_obs'])} district-years, {N['x2_bound']['n_regions']} districts; graph and standardization unchanged), so the WAIC is not comparable; none of the 15 terms changed credibility. All {3 * C.N_FURTHER} estimates for the 3 characteristics in the {C.N_FURTHER} rows ({C.N_FURTHER_DISTINCT} further specifications and {C.N_SAMERUN} same-run refits of the principal specification) were credible in the same direction as in the principal model. Between- and within-district components are per 1 standard deviation of the characteristic across all district-years; the rows per between- or within-district SD rescale them as exp(log RR × SD of the component / SD across all district-years), with limits rescaled likewise (SD ratios, between " + ", ".join(f"{l.lower()} {N['bw_sd'][k]['between']['ratio']:.2f}" for k, l in KEY4 if k in N["bw_sd"]) + "; within " + ", ".join(f"{l.lower()} {N['bw_sd'][k]['within']['ratio']:.2f}" for k, l in KEY4 if k in N["bw_sd"]) + "). Estimates for added terms and definitions are in the Supplementary Methods; overview in Fig. S2; within-district deviations in Fig. S6. PC, penalized complexity; SD, standard deviation; WAIC, widely applicable information criterion.")
VPL = [("spatial_structured", "Structured district effect"), ("spatial_unstructured", "Unstructured district effect"), ("fixed_forced_controls", "5 fixed adjustments"), ("fixed_hypothesis", "10 characteristics"), ("fixed_covariates", "All 15 fixed terms"), ("year_effects", "Year effects")]
def t_vpci():
    V = N["x2_vp"]; pc = lambda x: f"{100 * x:.1f}"
    rows = [[lab, pc(V[c]["plugin"]), pc(V[c]["med"]), f"{pc(V[c]['lo'])}-{pc(V[c]['hi'])}"] for c, lab in VPL]
    assert all(abs(100 * V[c]["plugin"] - N["vp"][c]) < 0.06 for c, _ in VPL if c in N["vp"])
    return (f"{T('vpci')}. Variance ratios of model components with posterior 95% intervals, principal model", ["Component", "Plug-in ratio, %", "Posterior median, %", "95% posterior interval, %"], rows,
            f"Variance of each component's contribution to the linear predictor across district-years divided by the variance of the full linear predictor. Plug-in ratios use posterior means and reproduce the main-text values; medians and intervals come from {V['fixed_hypothesis']['n']:,} joint posterior draws (post hoc), each ratio computed within a draw. Draw-based ratios for the district effects exceed the plug-in ratios because posterior means of district effects are shrunk and vary less than individual draws. Components covary, so the ratios are not additive shares and need not sum to 100%.")
def t_forced():
    D = N["x2_d264"]; F = N["x2_d264_fit"]; L = {"BYM2_total_area_effect_logRR": "Total district effect (posterior mean log RR)", "area_residual_logSIR_after_fixed": "Residual log ratio after fixed effects"}
    QS = list(L); rows = [[lab] + [fm(D[q][key]) for q in QS] for lab, key, fm in (("Spearman <i>ρ</i>", "spearman", lambda x: f"{x:.3f}"), ("Pearson <i>r</i>", "pearson", lambda x: f"{x:.3f}"), ("SD, fixed adjustments only", "sd_forced", lambda x: f"{x:.4f}"), ("SD, principal model", "sd_main", lambda x: f"{x:.4f}"), ("SD ratio, principal/fixed adjustments only", "sd_ratio", lambda x: f"{x:.3f}"))]
    ph = F["forced_irr"]["physicians_per_1000"]["raw"]; pm = N["x2_main_same"]["irr"]["physicians_per_1000"]["raw"]
    assert F["forced_irr"]["physicians_per_1000"]["cred"] and not N["x2_main_same"]["irr"]["physicians_per_1000"]["cred"]
    return (f"{T('forced')}. District effects with the 5 fixed adjustments only and with the 10 characteristics added", ["Statistic (229 districts)"] + [L[q] for q in QS], rows,
            f"Residual log ratio, log of observed over fixed-effect-predicted counts summed over 2019-2024. Both models were fitted in the same run with the same likelihood, priors, and graph (post hoc); WAIC {F['waic_forced']:,.1f} with the fixed adjustments only and {F['waic_main']:,.1f} with the 10 characteristics. Districts with posterior probability of RR > 1 of at least 0.95 or at most 0.05 numbered {F['n_hot_forced']} and {F['n_cold_forced']} with the fixed adjustments only and {F['n_hot_main']} and {F['n_cold_main']} in the principal model ({100 * F['agree']:.1f}% agreement, none in the opposite direction). The physician RR was {f3(ph)} with the fixed adjustments only and {f3(pm)} in the principal model; the other 4 adjustments were credible in the same direction in both. RR, rate ratio; SD, standard deviation; WAIC, widely applicable information criterion.")
def t_log1p():
    X = N["x2_log1p"]["irr"]; M = N["x2_main_same"]["irr"]; rows = []
    for g, ks in (("Characteristics", list(VARS)[:10]), ("Fixed adjustments", list(VARS)[10:])):
        rows.append(["__H__", g])
        for k in ks: rows.append([f"  {LAB[k]}", f3(M[k]["v"]) + (CR_A if M[k]["cred"] else ""), f3(X[k]["v"]) + (CR_A if X[k]["cred"] else ""), "Yes" if M[k]["cred"] != X[k]["cred"] else "No"])
    assert sum(r[-1] == "Yes" for r in rows if r[0] != "__H__") == len(N["x2_log1p"]["changed"]) == 2
    return (f"{T('log1p')}. Rate ratios when every covariate is log(x + 1)-transformed before standardization", ["Term", "Principal model (same-run refit), per 1 SD", "All covariates log(x + 1), per 1 SD of log(x + 1)", "Credibility changed"], rows,
            f"Rate ratios (95% credible interval). <sup>a</sup>Credible (unrounded interval excludes 1). The series rule for a uniform transformation (values below 0 set to missing, log(x + 1), mean imputation, z-score) was applied to all 15 covariates and the model refitted (post hoc). Estimates are per 1 SD on different scales, so only direction and credibility are comparable. WAIC {N['x2_log1p']['waic']:,.1f} versus {N['x2_main_same']['waic']:,.1f} for the same-run principal refit ({N['x2_log1p']['dwaic']:+.1f}). SD, standard deviation; WAIC, widely applicable information criterion.")
def t_waicse():
    d = rx("B145_waic_diff_se.csv"); L = {"main": "Principal (same-run refit)", "KH_II": "Knorr-Held type II", "KH_III": "Knorr-Held type III", "KH_IV": "Knorr-Held type IV"}
    rows = [[f"{L[r.model_B]} vs {L[r.model_A]}", f"{r.WAIC_A:,.1f}", f"{r.WAIC_B:,.1f}", f"{r.dWAIC_B_minus_A:,.1f}", f"{r.SE_diff:,.1f}", f"{r.z:.1f}"] for r in d.itertuples()]
    return (f"{T('waicse')}. WAIC differences between the principal model and Knorr-Held interaction types, with standard errors", ["Comparison (B vs A)", "WAIC A", "WAIC B", "Difference B − A", "SE of difference", "z"], rows,
            f"Standard error = √n × standard deviation of the {int(d.n.iloc[0]):,} pointwise WAIC differences (models refitted to save pointwise values; WAICs reproduce those of the original Knorr-Held fits). The type II-type IV difference lies within {abs(float(d[(d.model_A == 'KH_II') & (d.model_B == 'KH_IV')].z.iloc[0])):.1f} standard errors; the type III WAIC depended on initial values (20,021.2 or 20,027.1). SE, standard error; WAIC, widely applicable information criterion.")
def t_ofr():
    d = rx("S20_obs_fit_resid.csv"); rows = []
    from scipy.stats import spearmanr
    for per in ("2019-2024", "2019-2021", "2022-2024"):
        x = d[d.period == per]; q = lambda v: f"{v.median():.3f} ({v.quantile(.1):.3f}-{v.quantile(.9):.3f})"
        rows.append([per, q(x.SIR_obs), q(x.RR_fit), q(x.resid), f"{x.resid.min():.3f}-{x.resid.max():.3f}", f"{spearmanr(x.SIR_obs, x.RR_fit).correlation:.3f}"])
    return (f"{T('ofr')}. Observed standardized ratio, fitted rate ratio, and residual ratio of the 229 districts by period", ["Period", "Observed ratio, median (10th to 90th)", "Fitted ratio, median (10th to 90th)", "Residual ratio, median (10th to 90th)", "Residual ratio, range", "Spearman ρ, observed vs fitted"], rows,
            "Observed ratio = observed/expected count summed over the period; fitted ratio = posterior mean count of the principal model/expected count; residual ratio = observed/fitted count. Maps in Fig. S1.")
MKL = {"Consecutive cold": "Consecutive cold spot", "Diminishing cold": "Diminishing cold spot", "Diminishing hot": "Diminishing hot spot", "Intensifying cold": "Intensifying cold spot", "New cold": "New cold spot", "New hot": "New hot spot", "No pattern": "No pattern",
       "Persistent cold": "Persistent cold spot", "Persistent hot": "Persistent hot spot", "Sporadic cold": "Sporadic cold spot", "Sporadic hot": "Sporadic hot spot", "changed_vs_original": "Districts reclassified vs original"}
def t_mk():
    d = rx("S27_ehsa_mk_summary.csv"); assert d[d.category != "changed_vs_original"][["original_MK", "hamed_rao_MK", "MK_BH_FDR"]].sum().eq(N["n_districts"]).all()
    rows = [[MKL[r.category], str(r.original_MK), str(r.hamed_rao_MK), str(r.MK_BH_FDR)] for r in d.itertuples()]
    return (f"{T('mk')}. Emerging hot spot categories of the yearly standardized ratio under 3 trend tests (exploratory)", ["Category", "Mann-Kendall", "Hamed-Rao", "Benjamini-Hochberg"], rows,
            "Number of districts (of 229) per category. Yearly Getis-Ord Gi* z-scores of the 6 yearly standardized ratios (2019-2024) were classified by their significance pattern and the trend of z over years; the columns change only the trend test (original Mann-Kendall, Hamed-Rao modified Mann-Kendall, and Mann-Kendall with Benjamini-Hochberg correction).")
def t_gatesens():
    d = rx("A205_gate_threshold_sens.csv"); rows = []
    RL = {"①": ("Village sports facility deviation, k-fold of adjacent-year level", "k = 3"), "②": ("Public assistance collapse, 2021-2023 below p × mean of 2020 and 2024", "p = 20%"), "③": ("Adjacent-year cell screen, value below 1/k or above k times the adjacent-year mean (15 variables)", "k = 5")}
    for key, (lab, orig) in RL.items():
        x = d[d.rule.str.startswith(key)]; rows.append(["__H__", f"{lab} (original {orig})"])
        rows += [[f"  {r.threshold.replace('k=', 'k = ').replace('p=', 'p = ')}", str(int(r.n_cells_all_years)), str(int(r.n_cells_2019_24)), (str(int(r.overlap_with_original_S6_dev)) if pd.notna(r.overlap_with_original_S6_dev) else "–")] for r in x.itertuples()]
    return (f"{T('gatesens')}. Sensitivity of data-quality rule thresholds (flagged district-years)", ["Threshold", "Flagged, all years", "Flagged, 2019-2024", "Overlap with original 5 flagged"], rows,
            f"Counting only; no model was refitted. The 3 rules are distinct from the panel-gate check of 1.3-fold jumps in denominator columns (Table S{SN['checks']}). The public assistance rule, applied to the uncorrected source series, flagged the same {N['pa_fix']['collapse_cells']} district-years in {N['pa_fix']['collapse_cities']} cities at every threshold; the principal panel took all public assistance values from official welfare statistics ({N['pa_fix']['diff_cells']} district-years differed from the source series). Cell-screen flags were mostly village sports facilities and internal medicine specialists.")
FS = os.path.join(HERE, "figs", "SI")
SFIG = [("Fig_S1.png", FS, "Observed standardized ratio, fitted rate ratio of the principal model, and residual ratio (observed/fitted) of the 229 districts. (A–C) 2019-2024; (D–F) 2019-2021; (G–I) 2022-2024; within each row, observed, fitted, and residual ratio from left to right (values summarized in Table S{ofr}). Map lines delineate study areas and do not necessarily depict accepted national boundaries."),
        ("Fig_S2.png", FS, "Rate ratio per 1 standard deviation of the 10 characteristics (columns) across 71 specifications (rows), shown in 2 panels (A, B). Lines separate groups of specifications: principal model; graphs and priors; district effects; space-time interactions and the between-within split; likelihoods and year effects; adjustments and expected counts; urbanicity, road paving, and care use; lags, measurement, and panel corrections; samples; comparison outcomes. Filled circle, credible in the same direction as the principal model; open circle, not credible; cross, credible in the opposite direction; empty cell, term not in the model (in the between-within split, the 3 characteristics are replaced by their components; Table S{extra}). AR(1), first-order autoregressive; ICAR, intrinsic conditional autoregressive; kNN, k-nearest-neighbor; RW, random walk; SD, standard deviation."),
        ("Fig_S3.png", FS, "Rate ratios per 1 standard deviation with 95% credible intervals for negative-control exposures, an additional adjustment, and comparison outcomes. The 3 negative-control exposures (hit-and-run crashes, traffic culture index, and fires) and, separately, road paving rate as an additional adjustment (Table S{extra}; Supplementary Methods) were added to the principal model; the principal model was also refitted to treated hypertension and to newly suspected hypertension, and the principal-model estimates are shown, for the 3 credible characteristics (Table S{comp}). Marker shape distinguishes the groups; filled markers, credible; open markers, interval includes 1; dotted line, rate ratio = 1."),
        ("Fig_S4.png", FS, "E-values of the 3 credible associations for the point estimate (solid bars) and for the credible interval limit nearer 1 (hatched bars) (Table S{comp})."),
        ("Fig_S5.png", FS, "Rate ratios per 1 standard deviation with 95% credible intervals in 20 replicates with perturbation of the imputed 2019 obesity values (circles), pooled with Rubin's rules (diamonds), and in the principal model (open squares). (A) Public assistance recipients; (B) obesity; (C) public sports facilities (Table S{further}). Dotted line, rate ratio = 1."),
        ("Fig_S6.png", FS, "Within-district deviation of the log standardized ratio against the within-district deviation of each characteristic (district and year means removed, original units), descriptive and post hoc (Table S{extra}). (A, B) Public sports facilities; (C, D) obesity; (E, F) public assistance recipients; (G, H) walking rate; left panels 2019-2021, right panels 2022-2024. Small points, district-years; large points with vertical lines, means of deciles of the characteristic with 95% intervals; line, least-squares slope.")]
SREF = {
 "hall2015obesity": dict(type="journal", authors=["Hall JE", "do Carmo JM", "da Silva AA", "Wang Z", "Hall ME"], title="Obesity-induced hypertension: interaction of neurohumoral and renal mechanisms", journal="Circ Res", vol="116", year="2015", pages="991-1006", doi="10.1161/CIRCRESAHA.116.305697"),
 "roerecke2017effect": dict(type="journal", authors=["Roerecke M", "Kaczorowski J", "Tobe SW", "Gmel G", "Hasan OSM", "Rehm J"], title="The effect of a reduction in alcohol consumption on blood pressure: a systematic review and meta-analysis", journal="Lancet Public Health", vol="2", year="2017", pages="e108-e120", doi="10.1016/S2468-2667(17)30003-8"),
 "linneberg2015effect": dict(type="journal", authors=["Linneberg A", "Jacobsen RK", "Skaaby T", "Taylor AE", "Fluharty ME", "Jeppesen JL", "Bjorngaard JH"], title="Effect of smoking on blood pressure and resting heart rate: a Mendelian randomization meta-analysis in the CARTA Consortium", journal="Circ Cardiovasc Genet", vol="8", year="2015", pages="832-841", doi="10.1161/CIRCGENETICS.115.001225"),
 "lai2023associations": dict(type="journal", authors=["Lai KY", "Webster C", "Gallacher JE", "Sarkar C"], title="Associations of urban built environment with cardiovascular risks and mortality: a systematic review", journal="J Urban Health", vol="100", year="2023", pages="745-787", doi="10.1007/s11524-023-00764-5"),
 "vedanthan2019hypertension": dict(type="journal", authors=["Vedanthan R", "Ray M", "Fuster V", "Magenheim E"], title="Hypertension treatment rates and health care worker density", journal="Hypertension", vol="73", year="2019", pages="594-601", doi="10.1161/HYPERTENSIONAHA.118.11995"),
 "koh2024association": dict(type="journal", authors=["Koh H", "Kwon S", "Cho B"], title="Association of primary care physician supply with population mortality in South Korea: a pooled cross-sectional analysis", journal="Korean J Fam Med", vol="45", year="2024", pages="105-115", doi="10.4082/kjfm.23.0156")}
BASIS = {"Walking rate": ("Aerobic activity lowers blood pressure; walkability and incident hypertension", ["cornelissen2013exercise", "jones2021neighborhood"]),
         "Moderate-to-vigorous physical activity": ("Exercise training lowers blood pressure", ["cornelissen2013exercise"]),
         "Public sports facilities": ("Built environment for activity and cardiovascular risk", ["lai2023associations"]), "Village sports facilities": ("Built environment for activity in rural areas", ["lai2023associations"]),
         "Obesity": ("Obesity raises blood pressure", ["hall2015obesity"]), "High-risk drinking": ("Dose-dependent risk; reduction lowers blood pressure", ["cecchini2024alcohol", "roerecke2017effect"]),
         "Current smoking": ("Higher blood pressure per cigarette among smokers; chronic effect inconsistent", ["linneberg2015effect"]),
         "Screening uptake": ("Wider attendance dilutes the share meeting the criterion (selection)", []),
         "Internal medicine specialists": ("Treatment counts toward the criterion; care workforce and treatment", ["vedanthan2019hypertension", "koh2024association"]),
         "Public assistance recipients": ("Deprivation and hypertension; socioeconomic gradient in treatment", ["xu2022association", "kim2026socioeconomic"])}
import build_hbp as _BA
CR_A = "<sup>a</sup>"; EXTRA_ADD_TXT = ""
SR_ORDER = []
def sref_cite(keys):
    for k in keys:
        if k not in SR_ORDER: SR_ORDER.append(k)
    return ("[" + ", ".join(str(SR_ORDER.index(k) + 1) for k in keys) + "]") if keys else "Study rationale"

KH = N; O = pd.read_csv(os.path.join(RS, "S41_oos2024.csv")).iloc[0]; PP = pd.read_csv(os.path.join(RS, "S42_ppc.csv")).iloc[0]; VPS = pd.read_csv(os.path.join(RS, "S42_variance_partition.csv")).set_index("component")
SM = [
("Data and criterion check",
 f"The outcome table (Korean Statistical Information Service, KOSIS, DT_35007_N138) reports examinees meeting each metabolic syndrome criterion by district and sex, and DT_35007_N139 gives national counts by sex and age. Sejong, reported only at the province level, was included as 1 district. Across provinces, the share meeting the criterion correlated with the share with measured systolic pressure of 130 mm Hg or higher (r = {G['r_min']:.2f}-{G['r_max']:.2f} by year), and nationally the ratio of the 2 shares rose from {G['ratio2013']:.2f} (2013) to {G['ratio2024']:.2f} (2024) while the measured share stayed at {G['sbp_min']:.1f}%-{G['sbp_max']:.1f}%, consistent with a growing treated component (crude shares; diastolic pressure of 85-89 mm Hg could not be separated; Tables S{SN['checks']} and S{SN['national']}). "
 f"In 2018 the table counted {G['exam2018_m']:.1f} million examinees, {100*G['share2018']:.0f}% of those with measured blood pressure, and the share meeting the criterion among women was {G['f2018']:.1f}%, compared with {GF[2017]:.1f}% in 2017 and {GF[2019]:.1f}% in 2019; 2018 was therefore excluded from the main analysis."),
("Expected counts",
 "National rates among examinees in 2 sexes and 15 age groups (19 years or younger, 5-year groups from 20-24 to 80-84 years, and 85 years or older) were applied to the examinee age structure of each district. Because district examinees by age are not published, this structure was approximated from the resident population by sex and age and national age-specific screening rates, then rescaled to the observed number of examinees of each sex. Expected counts were rescaled each year so that national expected and observed totals matched. Sensitivity analyses used expected counts based on the resident population and unstandardized expected counts (examinees times the national rate)."),
("Model",
 f"The principal model was log \u03bc(i,t) = log E(i,t) + \u03b1 + \u03a3 \u03b2(k) x(k,i,t) + b(i) + \u03b3(t) + \u03bd(t), where the count of district i in year t is negative binomial with mean \u03bc(i,t), E(i,t) is the expected count, x(k,i,t) are the standardized characteristics and adjustments, b(i) is a scaled Besag-York-Molli\u00e9 2 district effect (mixing parameter posterior mean {N['phi']:.2f}), \u03b3(t) is a first-order random-walk year effect, and \u03bd(t) is an independent year effect. "
 f"The contact graph had {C.N_EDGES} neighboring pairs: queen contiguity ({C.N_EDGES_Q} pairs) plus links from island districts to the nearest mainland districts, with Jeju as a separate component. Penalized complexity priors gave probability 0.01 that a standard deviation exceeds 0.5 and probability 2/3 that the mixing parameter is below 0.5. RRs are exponentiated posterior means with 2.5th and 97.5th posterior percentiles. "
 "Software: R 4.6.0 with R-INLA 25.10.19, sf, spdep, Matrix, jsonlite, dplyr, ggplot2, and patchwork; Python with numpy, pandas, geopandas, scipy, statsmodels, pymannkendall, matplotlib, Pillow, pypdf, and python-docx for data preparation, trend tests, figures, and documents."),
("Robustness specifications",
 f"Multiverse: {N['mv_n']} models each contained a random subset of {C.NV_MIN} to {C.NV_MAX} of the 10 characteristics plus the 5 adjustments; a characteristic was subset-stable when its CrI excluded 1 in at least 75% of the models containing it, with at least 95% sign agreement. " + "Subsets containing each characteristic numbered " + ", ".join(f"{n_} for {LAB[k].lower()}" for k, n_ in N["r2"]["mv_n_subsets"].items()) + ". "
 "Knorr-Held interactions: type I, independent district-year effects; type II, a random walk over years within each district; type III, a spatial effect within each year; type IV, a space-time random walk, each with sum-to-zero constraints. Spatial+: the 10% of graph Laplacian eigenvectors with the smallest nonzero eigenvalues (after skipping 1 zero eigenvalue per connected component) were used to residualize each characteristic by least squares, and the residuals were restandardized. Restricted spatial regression made the district effect orthogonal to the characteristics. "
 "Other specifications: province-by-year independent effects; second-order random-walk and first-order autoregressive year effects; characteristics lagged by 1 and 2 years, with unlagged fits on the same years; intrinsic conditional autoregressive, independent, or no district effects; queen contiguity and k-nearest-neighbor graphs (k = 3 to 5); 3 prior variants; Poisson-lognormal likelihood; and, in a separate refit, Poisson, binomial, beta-binomial, and binomial with an observation-level random effect. "
 "Data variants: leaving out 1 province or 1 year at a time; even or odd years only; survey rates as 3-year moving averages; extreme values (more than 5 interquartile ranges beyond the yearly quartiles) interpolated within districts; and 20 perturbation replicates in which normal noise with the within-district standard deviation of the observed years was added to the imputed 2019 obesity values, pooled with Rubin's rules. "
 f"Model checks: 2024 counts were withheld and predicted (95% interval coverage {100*O.coverage95:.1f}%), and a posterior predictive check with {int(PP.n_samples)} draws gave 95% interval coverage of {100*PP.coverage95:.1f}%. Region-specific slopes for the 3 credible characteristics were examined after the principal results (post hoc). Period-by-characteristic interactions compared 2022-2024 with 2019-2021."),
("Further sensitivity analyses",
 f"Further specifications (Table S{SN['extra']}) changed 1 element of the principal model: urban population share replaced by quintile indicators or by a second-order random walk over 20 equal-count bins, alone or with the road paving rate (1 district with no published values in any year took the yearly mean); the share of patients treated outside their district of residence (all conditions, National Health Insurance statistics) and clinics per 100,000 residents, added singly or together; the mixing-parameter prior changed from the penalized complexity prior to Beta(1, 1) or Beta(0.5, 0.5), with the same precision prior; panels with neither correction, with only the village sports facility correction, or with only the public assistance correction, obtained by restoring the uncorrected raw values and restandardizing; and expected counts from 2015 national rates applied to every year without yearly rescaling, or with national rates at 75 years or older multiplied by 0.9 or 1.1 and rescaled each year. "
 "Because the district examinee table by sex could not be reread at this step, these alternative expected counts used district examinees by sex back-calculated from the principal expected counts, with yearly factors (1.0006-1.0012) that made district totals equal national totals by sex; the back-calculation reproduced the principal expected counts exactly (largest difference below 10<sup>−15</sup>). "
 f"A post hoc between-within model replaced each of the 3 credible characteristics by its district mean and its deviation from the district and year means. Standard errors of WAIC differences were √n times the standard deviation of the pointwise differences. Emerging hot spot categories were rechecked with the Hamed-Rao variance correction and with Benjamini-Hochberg correction of the trend tests (Table S{SN['mk']}), and thresholds of the data-quality rules were varied without refitting (Table S{SN['gatesens']}). "
 f"After the principal results, 4 further checks were run (post hoc): the 2 districts whose boundaries or province changed during 2019-2024 (Gunwi-gun, July 2023; Bucheon-si, January 2024) were set to missing (Table S{SN['extra']}); every covariate was log(x + 1)-transformed before standardization under the series rule for skewed covariates (Table S{SN['log1p']}); the principal model and the model with the 5 fixed adjustments only were refitted in the same run to compare district effects (Table S{SN['forced']}); and Gi* <i>P</i> values were corrected with the Benjamini-Hochberg procedure across the 229 districts (Table S{SN['hotcold']})."),
("Comparison outcomes, hot spots, and variance ratios",
 "Treated hypertension (examinees with existing hypertension, DT_35007_N105) and newly suspected hypertension (systolic 140 mm Hg or higher or diastolic 90 mm Hg or higher without treatment, DT_35007_N103) were standardized in the same way with all first-stage examinees as the denominator. "
 f"Getis-Ord Gi* used the 593-pair graph with each district included in its own neighborhood (row-standardized weights) and 2-sided normal <i>P</i> values; residual Moran's <i>I</i> used district means of Pearson residuals and {N['moran_perm']['nperm']} permutations (random seed {N['moran_perm']['seed']}). "
 f"The variance ratio of each component was the variance of its posterior-mean contribution to the linear predictor across district-years divided by the variance of the full linear predictor. Because components covary, the ratios are not additive shares and do not sum to 100% (here {C.VP_SUM:.1f}%). Posterior 95% intervals of the ratios came from {N['x2_vp']['fixed_hypothesis']['n']:,} joint posterior draws, with each ratio computed within a draw (post hoc; Table S{SN['vpci']}). E-values used RR + √(RR × (RR − 1)), with RR inverted below 1, for the point estimate and the CrI limit closer to 1."),
]

if __name__ == "__main__":
    from docx.shared import Pt
    J = TX(cite="bracket"); J.para("<b>Supplementary material</b>", sz=16, double=False); J.para(TITLE, sz=12, double=False, before=6); J.para("Seongdae Kim, Hongik University, Seoul, Republic of Korea. " + os.environ.get("AUTHOR_EMAIL", "") + "", sz=10, double=False, before=6)
    tabs = {"checks": t_checks, "national": t_national, "chars": t_chars, "moran": t_moran, "hotcold": t_hotcold, "rmoran": t_rmoran,
            "struct": lambda: t_spec(SPECS1, "struct", "Rate ratios per 1 standard deviation under alternative model structures"), "period": t_period, "interact": t_interact,
            "alt": lambda: t_spec(SPECS2, "alt", "Rate ratios per 1 standard deviation under alternative district effects, graphs, denominators, and periods"), "comp": t_comp, "further": t_further, "region": t_region,
            "sexage": t_sexage, "extra": t_extra, "waicse": t_waicse, "ofr": t_ofr, "mk": t_mk, "gatesens": t_gatesens, "vpci": t_vpci, "forced": t_forced, "log1p": t_log1p}
    order = sorted(SN, key=SN.get); assert set(order) == set(tabs) | {"all15"}, set(order) ^ (set(tabs) | {"all15"})
    built = {}
    for k in order:
        if k == "all15": built[k] = [t_all15(chr(97 + i), ALL[4 * i:4 * i + 4]) for i in range((len(ALL) + 3) // 4)]
        else: built[k] = [tabs[k]()]
    import build_hbp as _B0; J.para(f"Analysis code: Zenodo, https://doi.org/{_B0.ZENODO}; GitHub, {_B0.GITHUB} (MIT License).", sz=10, double=False, before=6)
    J.head("Contents", 1)
    J.para("Supplementary Methods", sz=10, double=False)
    from docx.shared import Cm as _Cm
    def _cp(t):
        q = J.para(t, sz=10, double=False); q.paragraph_format.left_indent = _Cm(0.6); q.paragraph_format.first_line_indent = _Cm(-0.6); return q
    for k in order: _cp(re.sub(r"[a-z]\. All 15", ". All 15", built[k][0][0].split(" (")[0]) if k == "all15" else built[k][0][0])
    for i, (f, d, cap) in enumerate(SFIG, 1): _cp(f"Fig. S{i}. " + cap.split(" (")[0].split(". ")[0])
    J.para("Checklist. STROBE and RECORD items and where they are reported", sz=10, double=False); J.para("References for the supplementary material", sz=10, double=False); J.para("Abbreviations", sz=10, double=False)
    J.page_break(); J.head("Supplementary Methods", 1)
    for h, t in SM:
        if h == "Further sensitivity analyses": t += f" Estimates for the added terms (rate ratio per 1 standard deviation, 95% credible interval) were {EXTRA_ADD_TXT}."
        J.head(h, 2); J.para(t, sz=11, double=False, align="justify", after=4)
    cur = "portrait"
    import build_hbp as _B
    def put_parts(J, t, fs, first_min, oneline):
        """All portrait. If a table does not fit at 8 pt or less, split the columns into part A/B/C (first-column labels repeated, footnotes in the last part)."""
        sec = J.doc.sections[-1]; avail = (sec.page_width - sec.left_margin - sec.right_margin) / 360000
        tiers = (8,)
        title, hdr, rows, foot = t; n = len(hdr)
        def sub(cols):
            rr = []
            for r in rows:
                if r and r[0] == "__H__": rr.append(r[:2])
                elif r and r[0] == "__SP__": rr.append(["__SP__"] + [""] * len(cols))
                else: rr.append([r[0]] + [r[j] if j < len(r) else "" for j in cols])
            return [hdr[0]] + [hdr[j] for j in cols], rr
        def ok(cols):
            h, rr = sub(cols)
            try: _B._fit(h, rr, avail, tiers=tiers, first_min=first_min, oneline=oneline); return True
            except ValueError: return False
        if ok(list(range(1, n))): return _B.put_table(J, t, fs=fs, first_min=first_min, oneline=oneline), 1
        groups = []; cur_ = []
        for j in range(1, n):
            if cur_ and not ok(cur_ + [j]): groups.append(cur_); cur_ = []
            cur_.append(j); assert ok(cur_), (title, j)
        groups.append(cur_)
        if len(groups) > 1:   # Balance: split the columns evenly into the same number of parts
            import math; per = math.ceil((n - 1) / len(groups)); bal = [list(range(1 + i, min(1 + i + per, n))) for i in range(0, n - 1, per)]
            if len(bal) == len(groups) and all(ok(g) for g in bal): groups = bal
        chunks = [rows]
        if oneline and len([r for r in rows if r and r[0] not in ("__H__", "__SP__")]) > 34:
            hh = (len(rows) + 1) // 2; chunks = [rows[:hh], rows[hh:]]
        k_ = 0; tot = len(groups) * len(chunks)
        for ch in chunks:
            for g in groups:
                if k_: J.page_break()
                h, _ = sub(g); rr = [r[:2] if r and r[0] == "__H__" else (["__SP__"] + [""] * len(g) if r and r[0] == "__SP__" else [r[0]] + [r[j] if j < len(r) else "" for j in g]) for r in ch]
                _B.put_table(J, (f"{title}\u00a0(part\u00a0{chr(65 + k_)})", h, rr, foot if k_ == tot - 1 else ""), fs=fs, first_min=first_min, oneline=oneline); k_ += 1
        return None, tot
    PARTS = {}
    for k in order:
        for t in built[k]:
            if cur != "portrait": J.new_page("portrait"); cur = "portrait"
            else: J.page_break()
            _, np_ = put_parts(J, t, 8, 0.20 if k in ("checks", "chars") else 0.44, k not in ("checks", "chars", "gatesens"))
            if np_ > 1: PARTS[k] = np_
    print("PARTS", PARTS)
    from PIL import Image
    from docx.shared import Cm
    FO = os.path.join(OUT, "SI_figs"); os.makedirs(FO, exist_ok=True)
    for i, (f, d, cap) in enumerate(SFIG, 1):
        im = Image.open(os.path.join(d, f)); assert min(im.info.get("dpi", (0, 0))) >= 299, (f, im.info.get("dpi"))
        bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[-1] if im.mode == "RGBA" else None); q = os.path.join(FO, f"Fig_S{i}.png"); bg.save(q, dpi=(300, 300))
        if cur != "portrait": J.new_page("portrait"); cur = "portrait"
        else: J.page_break()
        w_cm, h_cm = im.size[0] / 300 * 2.54, im.size[1] / 300 * 2.54; cap_cm = 0.45 * (len(cap) // 105 + 2) + 0.9; sc = min(1.0, 15.9 / w_cm, (23.6 - cap_cm) / h_cm); print("SIFIG", i, round(w_cm * sc, 2), "cm", round(sc, 3))   # Figure and legend on one page
        pp_ = J.para("", sz=10, double=False, before=6, after=6, align="center"); pp_.add_run().add_picture(q, width=Cm(w_cm * sc))
        p_ = J.para(f"<b>Fig. S{i}.</b>", sz=11, double=False, before=14, align="justify"); J._emit(p_, " " + cap.format(**SN), 10)
    J.page_break()
    put_parts(J, t_checklist(), 8, 0.20, False)
    J.new_page("portrait"); J.head("References for the supplementary material", 1)
    _BA.REFS.update({k: v for k, v in SREF.items() if k not in _BA.REFS}); J.raw = True
    for n_, k in enumerate(SR_ORDER, 1): J.para(_BA.dashes(f"[{n_}] {_BA.ref(k)}"), sz=11, double=False, after=2)
    J.raw = False; assert len(SR_ORDER) == len(set(k for _, ks in BASIS.values() for k in ks))
    J.page_break(); J.head("Abbreviations", 1)
    for a in ("BH, Benjamini-Hochberg", "CrI, credible interval", "Gi*, Getis-Ord local statistic", "ICAR, intrinsic conditional autoregressive", "KOSIS, Korean Statistical Information Service", "OR, odds ratio", "PC, penalized complexity", "RR, rate ratio", "SD, standard deviation", "SE, standard error", "SIR, standardized ratio", "WAIC, widely applicable information criterion"):
        J.para(a, sz=11, double=False)
    J.doc_title = "Supplementary material"; p = os.path.join(OUT, "Supplementary_material.docx"); J.save(p); to_pdf(p); print("ESM ok", {k: SN[k] for k in order})
