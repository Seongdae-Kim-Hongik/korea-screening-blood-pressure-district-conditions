#  D176: 전국 조율 추세 Mann-Kendall(2013–2024, 2018 부분 표본 제외; 기준 충족·수축기 ≥130) — results_gate/S0_judgement_national.csv
#  D181: 6년 표준화비 ≥1.10(크기 기준) 시군구 수와 그중 Gi* 핫스팟 수 — gi_hbp.csv
#  D201·D212: 권역 기울기 WAIC 변화 — results_std3/S50_region_slopes.csv
#  D029: 같은 실행 고정 조정만 대 10개 특성 WAIC 차 — HM_setcompare_HBP_std3.csv
#  D311: 특성별 부분집합 수 — numbers mv(이미 있음, 여기서 모아 둠)
import os, json, pandas as pd
from scipy.stats import kendalltau
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.abspath(os.path.join(HERE, "..", "..")); P = os.path.join(HERE, "numbers_hbp.json")
from rroot_hbp import ap as _ap   # v3 정본 읽기 경로(11/26)
N = json.load(open(P))
from decimal import Decimal, ROUND_HALF_UP
def hround(x, nd):   # numbers_hbp.round 와 같은 사사오입(B342), import 하면 numbers_hbp 전체가 다시 돌아서 복제
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))
G = pd.read_csv(os.path.join(AN, "results_gate", "S0_judgement_national.csv")); T = G[(G.sex == "T") & G.year.between(2013, 2024) & (G.year != 2018)].sort_values("year")
def mk(col):
    r = kendalltau(T.year, T[col]); return dict(tau=hround(float(r.statistic), 2), p=float(r.pvalue), n=int(len(T)))
GI = pd.read_csv(os.path.join(HERE, "gi_hbp.csv")); RG = pd.read_csv(_ap("results_std3", "S50_region_slopes.csv")).groupby("covariate").dWAIC_vs_common.first()
SC = pd.read_csv(_ap("HM_setcompare_HBP_std3.csv")).set_index("set").WAIC
N["r2"] = dict(mk_crit=mk("pct_flagged_hbp"), mk_sbp=mk("pct_sbp130"),
               sir_ge110=int((GI.SIR >= 1.10).sum()), sir_ge110_hot=int(((GI.SIR >= 1.10) & (GI.cls == "hot")).sum()), sir_lt090=int((GI.SIR < 0.90).sum()), sir_lt090_cold=int(((GI.SIR < 0.90) & (GI.cls == "cold")).sum()),
               region_dwaic={k: float(v) for k, v in RG.items()}, waic_same_diff=hround(float(SC["S1_narrative_full"]) - float(SC["REF_forced_only"]), 1),
               mv_n_subsets={k: int(v[2]) for k, v in N["mv"].items()})
json.dump(N, open(P, "w"), ensure_ascii=False, indent=1); print("r2", N["r2"])
