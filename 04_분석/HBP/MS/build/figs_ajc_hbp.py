# -*- coding: utf-8 -*-
#  시리즈 규칙: 컬러, 패널 문자 대문자·모든 패널 같은 크기(48 pt, r1 E064), 방위표 3배, 0-50-100 km 축척, 그림 안 설명문 없음, 한글 없음, 결합은 시군구 코드로만.
#  Fig 1 (A) 2018-24 SIR 지도 + Gi* 핫·콜드 윤곽 (B) 전국 의심 판정 비율 2011-24(2018 정의 변경) (C) 핫·기타·콜드 중앙값 · Fig 2 체육시설·수검률·걷기의 모형별 비
import os, json, unicodedata, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch, Rectangle, Polygon
from matplotlib.lines import Line2D
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SHP = os.environ.get("ST_SHP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "data", "boundary", "final.shp"))
HERE = os.path.dirname(os.path.abspath(__file__)); FIG = os.path.join(HERE, "figs"); OUTF = os.path.join(os.path.dirname(HERE), "out_ajc", "Figures"); os.makedirs(FIG, exist_ok=True); os.makedirs(OUTF, exist_ok=True)
N = json.load(open(os.path.join(HERE, "numbers_hbp.json"))); GI = pd.read_csv(os.path.join(HERE, "gi_hbp.csv"), dtype={"sigungu_cd": str})
MM = 1 / 25.4; W = 174 * MM; LW = 0.3
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.labelsize": 12, "xtick.labelsize": 10, "ytick.labelsize": 10, "legend.fontsize": 10, "legend.title_fontsize": 10, "axes.linewidth": 1.0, "xtick.major.width": 1.0, "ytick.major.width": 1.0, "lines.linewidth": 1.0, "pdf.fonttype": 42})   # E070: 축 제목 12 pt·눈금 10 pt(174 mm 원폭)
G = gpd.read_file(SHP)
if G.crs is None: G = G.set_crs(epsg=5179)   # E097·E294: Korea 2000 / Unified CS(좌표 범위 x 746–1,388 km·y 1,459–2,068 km로 확인)
assert G.crs.to_epsg() == 5179 and 7.0e5 < G.total_bounds[0] < 8.0e5 and 1.4e6 < G.total_bounds[1] < 1.5e6
G["cd"] = G.sigungu_cd.astype(str); G["sido"] = G.cd.str[:2]; SIDO = G.dissolve("sido"); XL = (G.total_bounds[0], G.total_bounds[2]); YL = (G.total_bounds[1], G.total_bounds[3])
LETTER = 48   # E064: 패널 문자 48 pt(규칙 48–64 pt), 모든 패널 같은 크기
def letter(ax, ch, dx=0.0, dy=1.03, fs=LETTER): ax.text(dx, dy, ch.upper(), transform=ax.transAxes, fontsize=fs, fontweight="bold", va="bottom", ha="left", clip_on=False)
def mapax(ax):
    SIDO.boundary.plot(ax=ax, color="#404040", linewidth=1.0); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.set_axis_off(); ax.set_aspect("equal")
    x0, x1 = XL; y0, y1 = YL; W_ = x1 - x0; H_ = y1 - y0; bx, by = x0 + 0.58 * W_, y0 + 0.04 * H_; hh = 0.012 * H_
    ax.add_patch(Rectangle((bx, by), 50000, hh, facecolor="black", edgecolor="black", linewidth=1.0)); ax.add_patch(Rectangle((bx + 50000, by), 50000, hh, facecolor="white", edgecolor="black", linewidth=1.0))
    for xx, lab in ((0, "0"), (50000, "50"), (100000, "100")): ax.text(bx + xx, by + hh + 0.008 * H_, lab, ha="center", va="bottom", fontsize=10)
    ax.text(bx + 108000, by + 0.5 * hh, "km", ha="left", va="center", fontsize=10)
    nx, ny = x0 + 0.90 * W_, y0 + 0.70 * H_
    ax.add_patch(Polygon([[nx - 0.036 * W_, ny], [nx + 0.036 * W_, ny], [nx, ny + 0.21 * H_]], closed=True, facecolor="black", edgecolor="none")); ax.text(nx, ny + 0.225 * H_, "N", ha="center", va="bottom", fontsize=24)
def save(fig, k, dpi):
    p = os.path.join(FIG, f"AJC_Figure_{k}.png"); fig.savefig(p, dpi=dpi, facecolor="white"); plt.close(fig)
    im = Image.open(p).convert("RGB"); im.save(p, dpi=(dpi, dpi)); im.save(os.path.join(OUTF, f"Figure_{k}.tif"), dpi=(dpi, dpi), compression="tiff_lzw"); return im.size
ND = "–"

# Fig 1 — (A) 지도 위 왼쪽, (B) 위 오른쪽, (C) 아래 전체 폭
fig = plt.figure(figsize=(W, 8.6))
ax = fig.add_axes([0.0, 0.43, 0.56, 0.50]); gg = G.merge(GI[["sigungu_cd", "SIR", "cls"]], left_on="cd", right_on="sigungu_cd", how="left"); assert gg.SIR.notna().all() and len(gg) == 229
BR = [0, 0.90, 0.95, 1.00, 1.05, 1.10, 9]; LB = ["<0.90", f"0.90{ND}0.94", f"0.95{ND}0.99", f"1.00{ND}1.04", f"1.05{ND}1.09", "≥1.10"]   # E094: 6계급(1.00 경계 유지)
PAL = ["#2166AC", "#67A9CF", "#D1E5F0", "#FDDBC7", "#EF8A62", "#B2182B"]
gg.plot(ax=ax, column="SIR", cmap=ListedColormap(PAL), norm=BoundaryNorm(BR, len(PAL)), edgecolor="#a0a0a0", linewidth=LW); mapax(ax)
gg[gg.cls == "cold"].boundary.plot(ax=ax, color="#08306B", linewidth=1.0, linestyle=(0, (2.0, 1.2))); gg[gg.cls == "hot"].boundary.plot(ax=ax, color="black", linewidth=1.1); letter(ax, "A", dy=0.93)
h = [Patch(facecolor=c, edgecolor="#777777", linewidth=0.5, label=l) for c, l in zip(PAL, LB)] + [Patch(facecolor="none", edgecolor="black", linewidth=1.1, label="Hot spot"), Patch(facecolor="none", edgecolor="#08306B", linewidth=1.0, linestyle="--", label="Cold spot")]
ax.legend(handles=h, title=f"Standardized ratio, 2019{ND}2024", loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3, frameon=False, columnspacing=0.8, handlelength=1.3)
b = fig.add_axes([0.70, 0.56, 0.28, 0.34]); ya = sorted(int(k) for k in N["rate_aux"]); yb = sorted(int(k) for k in N["rate"])
b.plot(ya, [N["rate_aux"][str(y)] for y in ya], color="#7f7f7f", marker="s", ms=4, lw=1.2, ls="--", label=f"2013{ND}2017")   # E058: 색+선 종류+표지
b.plot(yb, [N["rate"][str(y)] for y in yb], color="#B2182B", marker="o", ms=4, lw=1.2, ls="-", label=f"2019{ND}2024")
b.axvspan(2017.5, 2018.5, color="#e0e0e0", lw=0); b.set_ylim(0, 60); b.set_xticks([2013, 2016, 2019, 2022]); b.set_ylabel("Meeting criterion, %"); b.set_xlabel("Year")
b.legend(frameon=False, loc="lower right", handlelength=1.8); b.spines[["top", "right"]].set_visible(False); letter(b, "B", dx=-0.42, dy=1.02)
c = fig.add_axes([0.12, 0.07, 0.86, 0.22]); K = [("ob", "Obesity (self-reported)"), ("pa", "Public assistance"), ("sf", "Public sports facilities"), ("dens", "Population density")]
HC = N["hc"]; xs = np.arange(len(K)); cols = {"hot": "#B2182B", "other": "#BDBDBD", "cold": "#2166AC"}
for j, (cl, lab) in enumerate((("hot", "Hot spots"), ("other", "Other"), ("cold", "Cold spots"))):
    v = [HC[cl][k] / max(HC[c_][k] for c_ in HC) for k, _ in K]; c.bar(xs + (j - 1) * 0.26, v, 0.26, color=cols[cl], label=lab, edgecolor="none")
c.set_xticks(xs); c.set_xticklabels([l for _, l in K]); c.set_ylabel("Median, relative\nto highest group"); c.set_ylim(0, 1.15); c.spines[["top", "right"]].set_visible(False)
c.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.22), handlelength=1.0, columnspacing=0.8); letter(c, "C", dx=-0.14, dy=1.06)
s1 = save(fig, 1, 600)

# Fig 2 — 4개 특성의 모형별 비(1 SD당), 수치 라벨·credible 채움(E073)
RSD = os.path.join(os.path.dirname(os.path.dirname(HERE)), "..", "results_std3"); from rroot_hbp import ap as _ap; RSD = _ap("results_std3")   # v3 정본 읽기 경로(11/26)
VC = {"public_sport_fac": "ext__public_sport_fac_per100k", "walking_rate": "ext__walking_rate", "obesity_rate": "obesity_rate", "basic_livelihood_rate": "basic_livelihood_rate"}
def src(f):
    d = pd.read_csv(os.path.join(RSD, f)); return lambda v: (lambda x: (float(x.IRR.iloc[0]), float(x.lo.iloc[0]), float(x.hi.iloc[0]), bool(x.cred.iloc[0])))(d[d["cov"] == VC[v]])
LAB = {"public_sport_fac": "Public sports facilities\nper 100,000", "walking_rate": "Walking\nrate", "obesity_rate": "Obesity\n(self-reported)", "basic_livelihood_rate": "Public assistance\nrecipients"}
ORD = list(LAB)
MOD = [("Principal model", src("S3_main_IRR.csv"), "#000000", "o"),
       ("Knorr-Held type II", src("S43_part_KH_typeII.csv"), "#E08214", "P"),
       ("Knorr-Held type III", src("S43_part_KH_typeIII.csv"), "#8C510A", "*"),
       ("Knorr-Held type IV", src("S43_part_KH_typeIV.csv"), "#B2182B", "D"),
       ("Province-by-year effects", src("S41_part_C4_sido_year_iid.csv"), "#1B7837", "h"),
       ("Spatial+", src("S41_part_D1_spatial_plus.csv"), "#6a3d9a", "X"),
       ("Treated hypertension (comparison)", src("S41_part_H1_nco_HTNTC.csv"), "#2166AC", "s"),
       ("Suspected hypertension (comparison)", src("S41_part_H1_nco_UNDXHC.csv"), "#67A9CF", "v")]
for v in ORD: assert abs(MOD[0][1](v)[0] - N["main"][v][0]) < 1e-9 and abs(MOD[1][1](v)[0] - N["KH_typeII"][v][0]) < 1e-9 and abs(MOD[6][1](v)[0] - N["nco"]["HTNTC|" + v][0]) < 1e-9
vals = [MOD[j][1](v) for v in ORD for j in range(len(MOD))]; lo_all = min(t[1] for t in vals); hi_all = max(t[2] for t in vals)
fig, ax = plt.subplots(figsize=(W, 8.8)); fig.subplots_adjust(left=0.25, right=0.86, top=0.99, bottom=0.20)
off = np.linspace(-0.40, 0.40, len(MOD))
for i, v in enumerate(ORD):
    for (lab, f, col, mk), o in zip(MOD, off):
        e, lo, hi, cr = f(v); ax.plot([lo, hi], [i + o] * 2, color=col, lw=1.2)
        ax.plot(e, i + o, marker=mk, color=col, ms=6, mew=1.2, mfc=col if cr else "white", mec=col, ls="none")
        ax.text(1.01, i + o, f"{e:.3f}", transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=9, color=col)
ax.axvline(1, color="#404040", lw=1.0, ls=":"); ax.set_yticks(range(len(ORD))); ax.set_yticklabels([LAB[v] for v in ORD]); ax.invert_yaxis()
a0 = np.floor(lo_all * 100) / 100; a1 = np.ceil(hi_all * 100) / 100; xt = list(np.round(np.arange(a0, a1 + 0.0001, 0.01 if a1 - a0 <= 0.08 else 0.02), 2))
ax.set_xlim(xt[0], xt[-1]); ax.set_xticks(xt); ax.set_xticklabels([f"{x:.2f}" for x in xt]); ax.minorticks_off()
ax.set_xlabel("Rate ratio per 1 standard deviation (95% credible interval)"); ax.spines[["top", "right"]].set_visible(False)
hl = [Line2D([0], [0], color=c_, marker=m, lw=1.2, ms=6, mew=1.2, label=l) for l, _, c_, m in MOD] + [Line2D([0], [0], color="#404040", marker="o", lw=0, ms=6, label="Filled: credible"), Line2D([0], [0], color="#404040", marker="o", mfc="white", lw=0, ms=6, label="Open: interval includes 1")]
ax.legend(handles=hl, loc="upper center", bbox_to_anchor=(0.42, -0.07), ncol=2, frameon=False, handlelength=1.6, columnspacing=1.0)
s2 = save(fig, 2, 1200)
for k, s, d in ((1, s1, 600), (2, s2, 1200)): print(f"Fig{k}: {s[0]}x{s[1]} px = {s[0]/d*25.4:.0f} x {s[1]/d*25.4:.0f} mm @ {d} dpi")
