"""89b_walking_within_fig_hbpx.py - HBP variant of 89b.
Changes: TAG=HBP, variables = the 3 credible principal-model variables (public sports facilities, obesity, public assistance) + walking, periods = pre-specified windows W1 2019-21 / W2 2022-24,
         after two-way centring (district and year means removed), decile means +-1.96 SE of log SIR against raw-scale covariate deviations, OLS slope.
Input: 04_분석/HBP/panel_HBP_std3.csv (..._raw, cases, E). Outputs: results_std3_extra/figs/HBP_FS_twoway_within.png, results_std3_extra/S30_twoway_within_bins.csv"""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "04_분석", "HBP"); RX = f"{B}/results_std3_extra"; os.makedirs(f"{RX}/figs", exist_ok=True)
P = pd.read_csv(f"{B}/panel_HBP_std3.csv", encoding="utf-8-sig")
VARS = [("ext__public_sport_fac_per100k", "Public sports facilities per 100k"), ("obesity_rate", "Obesity rate (%)"), ("basic_livelihood_rate", "Basic-livelihood recipients (%)"), ("ext__walking_rate", "Walking practice (%)")]
P = P[(P.E > 0) & (P.cases > 0)].copy(); P["lsir"] = np.log(P.cases / P.E)
def tw(s, d): return s - d.groupby("fbd_region")[s.name].transform("mean") - d.groupby("year")[s.name].transform("mean") + s.mean()
P["s_dev"] = tw(P["lsir"], P)
P["period"] = np.where(P.year <= 2021, "2019-2021", "2022-2024")
rows = []; fig, axs = plt.subplots(len(VARS), 2, figsize=(8.5, 2.6 * len(VARS)), sharey=True)
for r_, (v, lab) in enumerate(VARS):
    P["w_dev"] = tw(P[v + "_raw"].rename(v + "_raw"), P)
    for ax, (per, d) in zip(axs[r_], P.groupby("period")):
        q = pd.qcut(d.w_dev, 10, labels=False, duplicates="drop"); g = d.groupby(q).agg(w=("w_dev", "mean"), s=("s_dev", "mean"), n=("s_dev", "size"), se=("s_dev", lambda x: x.std(ddof=1) / np.sqrt(len(x))))
        sl = np.polyfit(d.w_dev, d.s_dev, 1)[0]
        ax.scatter(d.w_dev, d.s_dev, s=3, color="#bdbdbd"); ax.errorbar(g.w, g.s, yerr=1.96 * g.se, fmt="o", color="black", ms=3.5, capsize=2)
        xs = np.linspace(d.w_dev.quantile(.01), d.w_dev.quantile(.99), 20); ax.plot(xs, sl * xs, color="black", lw=1)
        ax.axhline(0, color="grey", lw=0.5); ax.axvline(0, color="grey", lw=0.5); ax.set_title(f"{lab}, {per}", fontsize=8.5)
        ax.set_xlim(d.w_dev.quantile(.005), d.w_dev.quantile(.995)); ax.set_ylim(-0.06, 0.06); ax.tick_params(labelsize=7)
        for i, rr in g.iterrows(): rows.append(dict(variable=v, period=per, decile=int(i) + 1, cov_dev_mean=rr.w, logSIR_dev_mean=rr.s, se=rr.se, n=int(rr.n), ols_slope_all=sl))
    axs[r_][0].set_ylabel("Within deviation, log SIR", fontsize=8)
fig.supxlabel("Within-district deviation of the covariate (district and year means removed; original units)", fontsize=9)
plt.tight_layout(); fig.savefig(f"{RX}/figs/HBP_FS_twoway_within.png", dpi=300, facecolor="white")
R = pd.DataFrame(rows); R.to_csv(f"{RX}/S30_twoway_within_bins.csv", index=False, encoding="utf-8-sig"); print(R.groupby(["variable", "period"]).ols_slope_all.first())
