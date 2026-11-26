# -*- coding: utf-8 -*-
#  r2 A: D048·D290·E076(내부 코드 → 본문 용어), E056(RGB 컬러), E064·E065·E068(패널 문자 대문자·같은 크기·캡션 지칭), E066(패널 제목 → 캡션),
#        E069·E070(159 mm 원폭 설계: 축 제목 12 pt·눈금·범례 10 pt, S2 사양 라벨 10 pt), E079(전부 15.9 cm 폭으로 넣도록 159 mm 캔버스), E094·E100(S1 이산 6계급·swatch·가로 범례),
#        E097·E098(S1 각 지도 북침·축척, 본문 Fig.1과 같은 비율·위치), D161·E059(색 이름 없는 캡션을 위해 점 크기·모양으로 구분).
#  입력(읽기만): results_std3_extra/{S20_obs_fit_resid, S31_atlas_long, S31_atlas_rows, S43_part_negctl_road}.csv, results_std3/{S3_main_IRR, S3_negcontrol, S41_nco_detail, S41_evalues, S41_noise_rubin, S41_part_G2_noise_r*}.csv,
#        panel_HBP_std3.csv(89b와 같은 이원 중심화, 서술용), 00_shp/final.shp. 산출: build/figs/SI/Fig_S1–S6.png(300 dpi RGB), figs/SI/S6_twoway_within_bins_r2.csv(89b 표와 대조).
import os, glob, unicodedata, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch, Rectangle, Polygon
from matplotlib.lines import Line2D
from PIL import Image
NFC = lambda s: unicodedata.normalize("NFC", str(s))
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.abspath(os.path.join(HERE, "..", "..")); from rroot_hbp import ap as _ap; R = _ap("results_std3"); RX = os.path.join(AN, "results_std3_extra")
FO = os.path.join(HERE, "figs", "SI"); os.makedirs(FO, exist_ok=True)
MM = 1 / 25.4; W = 159 * MM; DPI = 300; LETTER = 48   # r3 A2 E064: SI 패널 문자도 인쇄 48 pt(규칙 48–64 pt, 본문 Fig. 1과 같음), 그림 안에서 모두 같은 크기. 쪽 높이로 줄어드는 S2만 56 pt(인쇄 ≈48.5 pt, esm SIFIG 배율 0.867)
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.labelsize": 12, "xtick.labelsize": 10, "ytick.labelsize": 10, "legend.fontsize": 10, "legend.title_fontsize": 10,
                     "axes.linewidth": 1.0, "xtick.major.width": 1.0, "ytick.major.width": 1.0, "lines.linewidth": 1.0})
def letter(ax, ch, dx=0.0, dy=1.02, fs=None): ax.text(dx, dy, ch, transform=ax.transAxes, fontsize=fs or LETTER, fontweight="bold", va="bottom", ha="left", clip_on=False)
def save(fig, k):
    p = os.path.join(FO, f"Fig_S{k}.png"); fig.savefig(p, dpi=DPI, facecolor="white"); plt.close(fig)
    im = Image.open(p).convert("RGB"); im.save(p, dpi=(DPI, DPI)); print(f"Fig S{k}: {im.size[0]}x{im.size[1]} px = {im.size[0]/DPI*25.4:.0f} x {im.size[1]/DPI*25.4:.0f} mm"); return im.size
FOC = ["basic_livelihood_rate", "obesity_rate", "ext__public_sport_fac_per100k"]
LAB = {"ext__walking_rate": "Walking rate", "moderate_pa_rate": "Moderate-vigorous activity", "ext__public_sport_fac_per100k": "Public sports facilities", "ext__village_sport_fac_per100k": "Village sports facilities",
       "obesity_rate": "Obesity", "ext__high_risk_drinking": "High-risk drinking", "ext__smoking_rate": "Current smoking", "ext__screening_uptake": "Screening uptake", "im_specialists_per_100k": "Internal medicine specialists",
       "basic_livelihood_rate": "Public assistance recipients"}
MAIN = pd.read_csv(os.path.join(R, "S3_main_IRR.csv")).set_index("cov")
PAL = ["#2166AC", "#67A9CF", "#D1E5F0", "#FDDBC7", "#EF8A62", "#B2182B"]   # 본문 Fig.1과 같은 6색
ND = "–"

# ── Fig S1: 관측비·적합비·잔차비 지도 3기간 × 3종(이산 6계급, 북침·축척 각 지도) ──
G = gpd.read_file(os.environ.get("ST_SHP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "data", "boundary", "final.shp")))
if G.crs is None: G = G.set_crs(epsg=5179)
assert G.crs.to_epsg() == 5179; G["region"] = G.region.map(NFC); G["sido"] = G.sigungu_cd.astype(str).str[:2]; SIDO = G.dissolve("sido"); XL = (G.total_bounds[0], G.total_bounds[2]); YL = (G.total_bounds[1], G.total_bounds[3])
OF = pd.read_csv(os.path.join(RX, "S20_obs_fit_resid.csv"), encoding="utf-8-sig"); OF["fbd_region"] = OF.fbd_region.map(NFC); assert set(OF.fbd_region) <= set(G.region)
BR_R = [0, 0.90, 0.95, 1.00, 1.05, 1.10, 9]; LB_R = ["<0.90", f"0.90{ND}0.94", f"0.95{ND}0.99", f"1.00{ND}1.04", f"1.05{ND}1.09", "≥1.10"]
BR_E = [0, 0.98, 0.99, 1.00, 1.01, 1.02, 9]; LB_E = ["<0.980", f"0.980{ND}0.989", f"0.990{ND}0.999", f"1.000{ND}1.009", f"1.010{ND}1.019", "≥1.020"]
def mapdeco(ax):
    SIDO.boundary.plot(ax=ax, color="#404040", linewidth=0.6); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.set_axis_off(); ax.set_aspect("equal")
    x0, x1 = XL; y0, y1 = YL; W_ = x1 - x0; H_ = y1 - y0; bx, by = x0 + 0.50 * W_, y0 + 0.04 * H_; hh = 0.022 * H_   # 본문 Fig.1과 같은 위치(동해 쪽 아래 빈 바다), r3 A2: 「100 km」가 오른쪽 열에서 잘리지 않게 0.58→0.50W
    ax.add_patch(Rectangle((bx, by), 50000, hh, facecolor="black", edgecolor="black", linewidth=0.6)); ax.add_patch(Rectangle((bx + 50000, by), 50000, hh, facecolor="white", edgecolor="black", linewidth=0.6))
    # r3 A2 E097: 0–50–100 km 눈금(본문 Fig. 1과 같은 2구간). 작은 지도에서 라벨이 겹치지 않게 0은 막대 왼쪽, 100 km는 오른쪽, 50은 가운데 눈금 위
    ax.text(bx - 0.015 * W_, by + hh / 2, "0", ha="right", va="center", fontsize=10); ax.text(bx + 100000 + 0.015 * W_, by + hh / 2, "100 km", ha="left", va="center", fontsize=10)
    ax.text(bx + 50000, by + hh + 0.012 * H_, "50", ha="center", va="bottom", fontsize=10)
    nx, ny = x0 + 0.92 * W_, y0 + 0.48 * H_   # 본문 Fig.1과 같은 비율(폭 0.072W, 높이 0.21H), 작은 지도에서 울릉도와 겹치지 않게 아래로
    ax.add_patch(Polygon([[nx - 0.036 * W_, ny], [nx + 0.036 * W_, ny], [nx, ny + 0.21 * H_]], closed=True, facecolor="black", edgecolor="none")); ax.text(nx, ny + 0.225 * H_, "N", ha="center", va="bottom", fontsize=12)
fig = plt.figure(figsize=(W, 197 * MM)); L_ = "ABCDEFGHI"; k = 0
cw, ch = 0.250, 0.255; xs0 = [0.083, 0.416, 0.749]; ys0 = [0.70, 0.43, 0.16]   # r3 A2 E064: 48 pt 문자를 지도 왼쪽 빈 칸에(지도·섬과 겹치지 않게), 지도 폭 39.8 mm
for i, per in enumerate(("2019-2024", "2019-2021", "2022-2024")):
    a = G.merge(OF[OF.period == per], left_on="region", right_on="fbd_region", how="left"); assert a.SIR_obs.notna().all() and len(a) == 229
    for j, col in enumerate(("SIR_obs", "RR_fit", "resid")):
        ax = fig.add_axes([xs0[j], ys0[i], cw, ch]); br = BR_E if col == "resid" else BR_R
        a.plot(ax=ax, column=col, cmap=ListedColormap(PAL), norm=BoundaryNorm(br, len(PAL)), edgecolor="#a0a0a0", linewidth=0.15); mapdeco(ax); fig.text(xs0[j] - 0.080, ys0[i] + ch, L_[k], fontsize=LETTER, fontweight="bold", va="top", ha="left"); k += 1
hR = [Patch(facecolor=c, edgecolor="#777777", linewidth=0.5, label=l) for c, l in zip(PAL, LB_R)]; hE = [Patch(facecolor=c, edgecolor="#777777", linewidth=0.5, label=l) for c, l in zip(PAL, LB_E)]
fig.legend(handles=hR, title="Observed or fitted ratio", loc="lower left", bbox_to_anchor=(0.04, 0.0), ncol=2, frameon=False, columnspacing=1.0, handlelength=1.2)
fig.legend(handles=hE, title="Residual ratio", loc="lower right", bbox_to_anchor=(0.96, 0.0), ncol=2, frameon=False, columnspacing=1.0, handlelength=1.2)
save(fig, 1)

# ── Fig S2: 민감도 지도(사양 × 특성), 두 패널 나란히, 이산 6계급·판정 기호 ──
A = pd.read_csv(os.path.join(RX, "S31_atlas_long.csv"), encoding="utf-8-sig"); RW = pd.read_csv(os.path.join(RX, "S31_atlas_rows.csv"), encoding="utf-8-sig")
PROV = {"11": "Seoul", "21": "Busan", "22": "Daegu", "23": "Incheon", "24": "Gwangju", "25": "Daejeon", "26": "Ulsan", "29": "Sejong", "31": "Gyeonggi", "32": "Gangwon", "33": "Chungbuk", "34": "Chungnam", "35": "Jeonbuk", "36": "Jeonnam", "37": "Gyeongbuk", "38": "Gyeongnam", "39": "Jeju"}
SL = {"principal": "Principal model", "knn3": "kNN graph, k = 3", "knn4": "kNN graph, k = 4", "knn5": "kNN graph, k = 5", "main_queen": "Queen graph", "pc_phi_flat": "Neutral mixing prior", "pc_relaxA": "Relaxed SD prior A",
      "pc_relaxB": "Relaxed SD prior B", "phi_prior_beta11": "Mixing Beta(1, 1)", "phi_prior_jeffreys": "Mixing Beta(0.5, 0.5)", "D1_spatial_plus": "Spatial+", "RSR": "Restricted spatial", "icar_besag": "ICAR district effect",
      "iid_only": "Independent district", "no_spatial": "No district effect", "KH_typeII": "Knorr-Held type II", "KH_typeIII": "Knorr-Held type III", "KH_typeIV": "Knorr-Held type IV", "bw_twoway": "Between-within split",
      "C1_poisson_lognormal": "Poisson-lognormal", "C2_rw2_year": "Second-order RW year", "C3_ar1_year": "AR(1) year effect", "C4_sido_year_iid": "Province-by-year", "B3_smooth_forced": "Smooth adjustments",
      "E_f75_0.9": "Rates 75+ × 0.9", "E_f75_1.1": "Rates 75+ × 1.1", "E_fixed2015": "Fixed 2015 rates", "access_both": "Both care-use terms", "access_clinics": "Clinics added", "access_outside": "Outside care added",
      "negctl_road": "Road paving added", "urban_q5_plus_road": "Quintiles + road", "urban_quintile": "Urban quintiles", "urban_rw2": "Urban smooth", "E0_nolag_from2020": f"Unlagged, 2020{ND}2024", "E0_nolag_from2021": f"Unlagged, 2021{ND}2024",
      "E1_lag1": "Lagged 1 year", "E2_lag2": "Lagged 2 years", "F3_extreme_R7": "Extremes interpolated", "G1_kchs_ma3": "3-year moving average", "G2_noise_rubin20": "Perturbed obesity", "panel_blonly": "Assistance fix only",
      "panel_orig": "No panel fixes", "panel_vonly": "Village fix only", "H4_even_years": "Even years", "H4_odd_years": "Odd years", "H1_nco_HTNTC": "Treated hypertension", "H1_nco_UNDXHC": "Newly suspected"}
for c_, nm in PROV.items(): SL[f"F1_drop_sido_{c_}"] = f"Without {nm}"
for y in range(2019, 2025): SL[f"F2_drop_year_{y}"] = f"Without {y}"
rows = list(RW.analysis); grps = list(RW.group); assert set(rows) == set(A.analysis) and all(r in SL for r in rows), set(rows) - set(SL)
assert all(len(SL[r]) <= 22 for r in rows), [SL[r] for r in rows if len(SL[r]) > 22]
HYP = list(LAB); V = np.full((len(rows), len(HYP)), np.nan); SYM = np.full(V.shape, "", dtype=object)
for i, an in enumerate(rows):
    for j, c in enumerate(HYP):
        x = A[(A.analysis == an) & (A["cov"] == c)]
        if len(x):
            ir = float(x.IRR.iloc[0]); V[i, j] = ir; cr = bool(x.cred.iloc[0]); same = np.sign(np.log(ir)) == np.sign(np.log(MAIN.loc[c, "IRR"]))
            SYM[i, j] = "●" if cr and same else ("×" if cr else "○")
cmap = ListedColormap(PAL); norm = BoundaryNorm(BR_E, len(PAL)); half = (len(rows) + 1) // 2
fig = plt.figure(figsize=(W, 210 * MM)); top, bot = 0.735, 0.115
for p_, (s, e) in enumerate(((0, half), (half, len(rows)))):
    ax = fig.add_axes([0.248 + p_ * 0.50, bot + (top - bot) * (1 - (e - s) / half), 0.250, (top - bot) * (e - s) / half])
    M = np.ma.masked_invalid(V[s:e]); ax.imshow(M, aspect="auto", cmap=cmap, norm=norm, interpolation="nearest")
    for i in range(e - s):
        for j in range(len(HYP)):
            if SYM[s + i, j]: ax.text(j, i, SYM[s + i, j], ha="center", va="center", fontsize=8, color="black")
    ax.set_xticks(range(len(HYP))); ax.xaxis.tick_top(); ax.set_xticklabels([LAB[c] for c in HYP], rotation=90, fontsize=10)
    ax.set_yticks(range(e - s)); ax.set_yticklabels([SL[r] for r in rows[s:e]], fontsize=10); ax.tick_params(length=0)
    for i in range(s + 1, e):
        if grps[i] != grps[i - 1]: ax.axhline(i - s - 0.5, color="black", lw=1.0)
    ax.set_xlim(-0.5, len(HYP) - 0.5); letter(ax, "AB"[p_], dx=-0.95, dy=1.0, fs=56)
hS = [Patch(facecolor=c, edgecolor="#777777", linewidth=0.5, label=l) for c, l in zip(PAL, LB_E)]
hM = [Line2D([0], [0], marker="o", color="black", lw=0, ms=6, label="Credible, same direction"), Line2D([0], [0], marker="o", mfc="white", color="black", lw=0, ms=6, label="Not credible"), Line2D([0], [0], marker="x", color="black", lw=0, ms=6, label="Credible, opposite direction")]
fig.legend(handles=hS, title="Rate ratio per 1 SD", loc="lower left", bbox_to_anchor=(0.0, 0.0), ncol=3, frameon=False, columnspacing=0.6, handlelength=1.0)
fig.legend(handles=hM, loc="lower right", bbox_to_anchor=(1.0, 0.0), ncol=1, frameon=False, handlelength=1.0)
save(fig, 2)

# ── Fig S3: 음성대조 노출·비교 결과·주모형(묶음 머리, 색+표지) ──
NC = pd.read_csv(os.path.join(R, "S3_negcontrol.csv")); NDt = pd.read_csv(os.path.join(R, "S41_nco_detail.csv")); RD = pd.read_csv(os.path.join(RX, "S43_part_negctl_road.csv"))
NCL = {"hit_and_run_rate": "Hit-and-run crashes", "traffic_culture_index": "Traffic culture index", "fires_per_10000": "Fires"}
grp = [("Negative-control exposures", "#1B7837", "s", [(NCL[r.cov], r.IRR, r.lo, r.hi, bool(r.cred)) for r in NC.itertuples()]),   # r3 #8: 도로 포장률은 음성대조가 아니라 추가 조정(표 S extra)
       ("Additional adjustment", "#7F7F7F", "^", [(lambda x: ("Road paving rate", x.IRR, x.lo, x.hi, bool(x.cred)))(RD[RD["cov"] == "road_pavement_rate"].iloc[0])]),
       ("Treated hypertension (comparison)", "#2166AC", "D", [(LAB[c], *NDt[(NDt.analysis == "H1_nco_HTNTC") & (NDt["cov"] == c)][["IRR", "lo", "hi"]].iloc[0].tolist(), bool(NDt[(NDt.analysis == "H1_nco_HTNTC") & (NDt["cov"] == c)].cred.iloc[0])) for c in FOC]),
       ("Newly suspected hypertension (comparison)", "#67A9CF", "v", [(LAB[c], *NDt[(NDt.analysis == "H1_nco_UNDXHC") & (NDt["cov"] == c)][["IRR", "lo", "hi"]].iloc[0].tolist(), bool(NDt[(NDt.analysis == "H1_nco_UNDXHC") & (NDt["cov"] == c)].cred.iloc[0])) for c in FOC]),
       ("Elevated blood pressure criterion (principal model)", "#B2182B", "o", [(LAB[c], MAIN.loc[c, "IRR"], MAIN.loc[c, "lo"], MAIN.loc[c, "hi"], bool(MAIN.loc[c, "cred"])) for c in FOC])]
nrow = sum(len(g[3]) + 1 for g in grp); fig, ax = plt.subplots(figsize=(W, 0.21 * nrow + 1.5)); fig.subplots_adjust(left=0.36, right=0.97, top=0.98, bottom=0.17)
y = 0; yt, yl = [], []
for gname, col, mk, items in grp:
    ax.text(-0.53, y, gname, transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=10, fontweight="bold"); y += 1
    for lab, e, lo, hi, cr in items:
        ax.plot([lo, hi], [y, y], color=col, lw=1.4); ax.plot(e, y, marker=mk, color=col, mfc=col if cr else "white", mec=col, ms=7, mew=1.3, ls="none"); yt.append(y); yl.append("  " + lab); y += 1
ax.axvline(1, color="#404040", lw=1.0, ls=":"); ax.set_yticks(yt); ax.set_yticklabels(yl); ax.set_ylim(y - 0.4, -0.6); ax.tick_params(axis="y", length=0)
fig.text(0.5, 0.06, "Rate ratio per 1 standard deviation (95% credible interval)", ha="center", va="bottom", fontsize=12); ax.spines[["top", "right", "left"]].set_visible(False)
fig.legend(ncol=2, bbox_to_anchor=(0.5, 0.0), handles=[Line2D([0], [0], color="#404040", marker="o", lw=0, ms=7, label="Filled, credible"), Line2D([0], [0], color="#404040", marker="o", mfc="white", lw=0, ms=7, label="Open, interval includes 1")], loc="lower center", frameon=False)   # r3: 줄 추가 뒤 아래 왼쪽 범례가 자료와 겹침 → 축 제목 아래 가로 범례
save(fig, 3)

# ── Fig S4: E-value(점추정·1에 가까운 CrI 한계) ──
EV = pd.read_csv(os.path.join(R, "S41_evalues.csv")).set_index("cov").loc[FOC].reset_index()
fig, ax = plt.subplots(figsize=(W, 62 * MM)); fig.subplots_adjust(left=0.30, right=0.97, top=0.97, bottom=0.42); yy = np.arange(len(EV))
ax.barh(yy - 0.19, EV.E_point - 1, 0.36, left=1, color="#B2182B", label="Point estimate"); ax.barh(yy + 0.19, EV.E_limit - 1, 0.36, left=1, color="#67A9CF", hatch="///", edgecolor="white", label="Credible interval limit nearer 1")
for y_, a_, b_ in zip(yy, EV.E_point, EV.E_limit): ax.text(a_ + 0.003, y_ - 0.19, f"{a_:.2f}", va="center", fontsize=10); ax.text(b_ + 0.003, y_ + 0.19, f"{b_:.2f}", va="center", fontsize=10)
ax.set_xlim(1, round(EV.E_point.max() * 1.06, 2)); ax.set_yticks(yy); ax.set_yticklabels([LAB[c] for c in EV["cov"]]); ax.invert_yaxis(); ax.set_xlabel("E-value (risk ratio scale)"); ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.35, -0.42), ncol=2, frameon=False)
save(fig, 4)

# ── Fig S5: 대치값 교란 20회·Rubin 통합·주모형(패널 A–C) ──
NZ = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(R, "S41_part_G2_noise_r*.csv")))]); RB = pd.read_csv(os.path.join(R, "S41_noise_rubin.csv")).set_index("cov")
nrep = NZ.analysis.nunique(); assert nrep == 20
fig, axs = plt.subplots(1, 3, figsize=(W, 125 * MM), sharey=True); fig.subplots_adjust(left=0.20, right=0.98, top=0.83, bottom=0.14, wspace=0.12)   # r3 A2 E064: 48 pt 문자 자리
ylab = [f"Replicate {i}" for i in range(1, nrep + 1)] + ["Pooled (Rubin)", "Principal model"]
for p_, (ax, c) in enumerate(zip(axs, FOC)):
    d = NZ[NZ["cov"] == c].sort_values("analysis").reset_index(drop=True); yy = np.arange(nrep)
    ax.errorbar(d.IRR, yy, xerr=[d.IRR - d.lo, d.hi - d.IRR], fmt="o", color="#67A9CF", ms=4, capsize=0, lw=1.0)
    e, lo, hi = RB.loc[c, "IRR_pooled"], RB.loc[c, "lo"], RB.loc[c, "hi"]; ax.errorbar([e], [nrep], xerr=[[e - lo], [hi - e]], fmt="D", color="#B2182B", ms=6, lw=1.4)
    e, lo, hi = MAIN.loc[c, "IRR"], MAIN.loc[c, "lo"], MAIN.loc[c, "hi"]; ax.errorbar([e], [nrep + 1], xerr=[[e - lo], [hi - e]], fmt="s", color="black", mfc="white", ms=6, lw=1.4)
    ax.axvline(1, color="#404040", lw=1.0, ls=":"); ax.spines[["top", "right"]].set_visible(False); ax.locator_params(axis="x", nbins=3); letter(ax, "ABC"[p_], dx=0.0, dy=1.0)
axs[0].set_yticks(range(nrep + 2)); axs[0].set_yticklabels(ylab); axs[0].invert_yaxis(); axs[0].tick_params(axis="y", length=0)
fig.supxlabel("Rate ratio per 1 standard deviation (95% credible interval)", fontsize=12)
save(fig, 5)

# ── Fig S6: 지역 내 편차 산점도(89b와 같은 이원 중심화·10분위 평균 ±1.96 SE·OLS 기울기, 서술용) ──
P = pd.read_csv(_ap("panel_HBP_std3.csv"), encoding="utf-8-sig")
VARS6 = [("ext__public_sport_fac_per100k", "Public sports facilities per 100,000 residents"), ("obesity_rate", "Obesity, %"), ("basic_livelihood_rate", "Public assistance recipients per 100 residents"), ("ext__walking_rate", "Walking rate, %")]
P = P[(P.E > 0) & (P.cases > 0)].copy(); P["lsir"] = np.log(P.cases / P.E)
def tw(s, d): return s - d.groupby("fbd_region")[s.name].transform("mean") - d.groupby("year")[s.name].transform("mean") + s.mean()
P["s_dev"] = tw(P["lsir"], P); P["period"] = np.where(P.year <= 2021, "2019-2021", "2022-2024")
fig, axs = plt.subplots(4, 2, figsize=(W, 196 * MM), sharey=True); fig.subplots_adjust(left=0.14, right=0.98, top=0.905, bottom=0.075, hspace=1.32, wspace=0.10)   # r3 A2 E064: 48 pt 문자 자리(행 간격·위 여백)
OUTB = []; k = 0
for r_, (v, lab) in enumerate(VARS6):
    P["w_dev"] = tw(P[v + "_raw"].rename(v + "_raw"), P)
    for ax, (per, d) in zip(axs[r_], P.groupby("period")):
        q = pd.qcut(d.w_dev, 10, labels=False, duplicates="drop"); g = d.groupby(q).agg(w=("w_dev", "mean"), s=("s_dev", "mean"), n=("s_dev", "size"), se=("s_dev", lambda x: x.std(ddof=1) / np.sqrt(len(x))))
        sl = np.polyfit(d.w_dev, d.s_dev, 1)[0]
        ax.scatter(d.w_dev, d.s_dev, s=2, color="#9ECAE1", linewidths=0, rasterized=True); ax.errorbar(g.w, g.s, yerr=1.96 * g.se, fmt="o", color="#08306B", ms=5, capsize=0, lw=1.2)
        xs_ = np.linspace(d.w_dev.quantile(.01), d.w_dev.quantile(.99), 20); ax.plot(xs_, sl * xs_, color="#B2182B", lw=1.5)
        ax.axhline(0, color="#808080", lw=0.6); ax.axvline(0, color="#808080", lw=0.6); ax.set_xlim(d.w_dev.quantile(.005), d.w_dev.quantile(.995)); ax.set_ylim(-0.06, 0.06)
        ax.spines[["top", "right"]].set_visible(False); ax.locator_params(axis="x", nbins=4); letter(ax, "ABCDEFGH"[k], dx=-0.02, dy=1.0); k += 1
        for i, rr in g.iterrows(): OUTB.append(dict(variable=v, period=per, decile=int(i) + 1, cov_dev_mean=rr.w, logSIR_dev_mean=rr.s, se=rr.se, n=int(rr.n), ols_slope_all=sl))
    fig.text(0.56, axs[r_][0].get_position().y0 - 0.036, f"Within-district deviation, {lab[0].lower() + lab[1:]}", ha="center", va="top", fontsize=12)
fig.supylabel("Within-district deviation of the log standardized ratio", fontsize=12)
save(fig, 6)
OB = pd.DataFrame(OUTB); OB.to_csv(os.path.join(FO, "S6_twoway_within_bins_r2.csv"), index=False)
REF = pd.read_csv(os.path.join(RX, "S30_twoway_within_bins.csv"), encoding="utf-8-sig"); mg = OB.merge(REF, on=["variable", "period", "decile"], suffixes=("", "_ref"))
assert len(mg) == len(REF) and np.allclose(mg.logSIR_dev_mean, mg.logSIR_dev_mean_ref) and np.allclose(mg.ols_slope_all, mg.ols_slope_all_ref), "89b 표와 같은 값"
print("SI figs ok", FO)
