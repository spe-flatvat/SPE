"""Figures (SVG + PNG) and their source CSVs from the independent aggregates.
Usage: python3 -I Figures.py RESULTS_DIR FIG_DIR
Palette: Okabe-Ito (colour-vision-safe): SQ #0072B2, F #D55E00, N3 #009E73. Series are also distinguished by line style/marker and direct labels.
Non-converged series are drawn dashed/hatched and labelled 'ref'."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RES, FIG = Path(sys.argv[1]), Path(sys.argv[2])
(FIG / "data").mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": ["Noto Sans CJK JP", "DejaVu Sans"], "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25,
                     "grid.linewidth": .6, "axes.linewidth": .8, "font.size": 9, "lines.linewidth": 1.8, "svg.fonttype": "none", "svg.hashsalt": "spe-integrated-20261211", "figure.dpi": 110})
COL = {"SQ": "#0072B2", "F": "#D55E00", "N3": "#009E73"}
LS = {"SQ": "-", "F": "--", "N3": "-."}
M = pd.read_csv(RES / "Metrics_Annual.csv")
SS = pd.read_csv(RES / "Series_Status.csv")
PATHS = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
PL = {("C", "NEGATIVE_M05"): "C NEGATIVE_M05", ("C", "BASE_1PCT"): "C BASE_1PCT", ("A", "NEGATIVE_M05"): "A NEGATIVE_M05"}
def save(fig, name, data, note):
    fig.text(0.01, -0.02, note, fontsize=6.5, color="#555", ha="left", va="top")
    fig.savefig(FIG / f"{name}.svg", bbox_inches="tight", metadata={"Date": None}); fig.savefig(FIG / f"{name}.png", dpi=150, bbox_inches="tight", metadata={"Software": None}); plt.close(fig)
    data.to_csv(FIG / "data" / f"{name}.csv", index=False, float_format="%.8g")
def label_end(ax, x, y, text, color):
    ax.annotate(text, (x, y), xytext=(3, 0), textcoords="offset points", color=color, fontsize=8, va="center")

# F01 real GDP, BACKGROUND
fig, axs = plt.subplots(1, 3, figsize=(11, 3.4), sharey=False)
rows = []
for ax, (c, p) in zip(axs, PATHS):
    for pol in ("SQ", "F", "N3"):
        d = M[(M.condition == c) & (M.path == p) & (M.risk_case == "BACKGROUND") & (M.policy == pol)]
        ax.plot(d.year, d.real_gdp_trn, color=COL[pol], ls=LS[pol], label=pol); label_end(ax, 2055, d.real_gdp_trn.iloc[-1], pol, COL[pol])
        rows.append(d[["condition", "path", "policy", "year", "real_gdp_trn"]])
    ax.set_title(PL[(c, p)], fontsize=9); ax.set_xlabel("年"); ax.set_xlim(2026, 2060)
axs[0].set_ylabel("実質GDP(兆円・実質)")
fig.suptitle("F01 実質GDPの推移(BACKGROUND=危機なし、候補設定)", fontsize=10, x=0.01, ha="left")
save(fig, "F01_real_gdp_background", pd.concat(rows), "出典: Annual_candidate.csv (9b687e8c)。単位: 兆円(実質)。")

# F02 policy differences vs SQ in 2055 (BACKGROUND) real GDP and PB
x = M[(M.risk_case == "BACKGROUND") & (M.year == 2055)]
rows = []
fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
w = .35
for ax, (metric, ttl, unit) in zip(axs, (("real_gdp_trn", "実質GDP 2055 政策−SQ", "兆円(実質)"), ("pb", "プライマリーバランス 2055 政策−SQ", "兆円(名目)"))):
    for i, pol in enumerate(("F", "N3")):
        vals = []
        for c, p in PATHS:
            d = x[(x.condition == c) & (x.path == p)].set_index("policy")[metric]
            vals.append(d[pol] - d["SQ"]); rows.append(dict(metric=metric, policy=pol, path=PL[(c, p)], value=vals[-1]))
        b = ax.bar(np.arange(3) + (i - .5) * w, vals, w - .04, color=COL[pol], label=f"{pol}−SQ")
        for r, v in zip(b, vals):
            ax.text(r.get_x() + r.get_width() / 2, v + (1.5 if v >= 0 else -1.5), f"{v:+.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.5)
    ax.axhline(0, color="#333", lw=.8); ax.set_xticks(range(3)); ax.set_xticklabels([PL[k] for k in PATHS], fontsize=8); ax.set_title(ttl, fontsize=9); ax.set_ylabel(unit); ax.legend(frameon=False, fontsize=8)
fig.suptitle("F02 同条件SQ比の差(BACKGROUND、2055年)", fontsize=10, x=0.01, ha="left")
save(fig, "F02_policy_diff_vs_sq_2055", pd.DataFrame(rows), "出典: Annual_candidate.csv。水準差であり損失差ではない。")

# F03 cumulative loss vs same-policy background
fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.5), sharey=True)
rows = []
for ax, (c, p) in zip(axs, PATHS):
    for j, risk in enumerate(("TAIWAN", "NANKAI", "COMPOUND")):
        for i, pol in enumerate(("SQ", "F", "N3")):
            r = SS[(SS.condition == c) & (SS.path == p) & (SS.risk_case == risk) & (SS.policy == pol)].iloc[0]
            nc = r.series_class != "CONVERGED"
            ax.bar(j + (i - 1) * .27, r.cumulative_real_gdp_loss_vs_bg, .25, color=COL[pol], hatch="///" if nc else None, edgecolor="white" if not nc else "#222", lw=.4, label=pol if j == 0 else None)
            rows.append(dict(condition=c, path=p, risk_case=risk, policy=pol, cumulative_loss=r.cumulative_real_gdp_loss_vs_bg, series_class=r.series_class))
    ax.set_xticks(range(3)); ax.set_xticklabels(["台湾", "南海", "複合"]); ax.set_title(PL[(c, p)], fontsize=9)
axs[0].set_ylabel("累積実質GDP損失 2026–55(兆円・実質)"); axs[0].legend(frameon=False, fontsize=8)
fig.suptitle("F03 同政策BACKGROUND比の累積損失(斜線=未収束参考値)", fontsize=10, x=0.01, ha="left")
save(fig, "F03_cumulative_loss", pd.DataFrame(rows), "損失=同条件・同政策のBACKGROUND実質GDP−危機系列の実質GDP、2026–2055合計。")

# F04 backlog COMPOUND
fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.4), sharey=True)
rows = []
for ax, (c, p) in zip(axs, PATHS):
    for pol in ("SQ", "F", "N3"):
        d = M[(M.condition == c) & (M.path == p) & (M.risk_case == "COMPOUND") & (M.policy == pol)]
        nc = SS[(SS.condition == c) & (SS.path == p) & (SS.risk_case == "COMPOUND") & (SS.policy == pol)].series_class.iloc[0] != "CONVERGED"
        ax.plot(d.year, d.backlog_real_trn, color=COL[pol], ls=":" if nc else LS[pol], label=pol + ("(未収束・参考)" if nc else ""))
        rows.append(d[["condition", "path", "policy", "year", "backlog_real_trn"]].assign(nonconverged_reference=nc))
    ax.set_title(PL[(c, p)], fontsize=9); ax.legend(frameon=False, fontsize=7.5)
axs[0].set_ylabel("復旧残高(兆円・実質)")
fig.suptitle("F04 複合危機の未復旧残高", fontsize=10, x=0.01, ha="left")
save(fig, "F04_backlog_compound", pd.concat(rows), "backlog_real_trn。点線=収束フラグ未達の系列(参考)。")

# F05 fiscal: debt/GDP and uncovered/GDP for BACKGROUND
fig, axs = plt.subplots(2, 3, figsize=(11.5, 5.6), sharex=True)
rows = []
for k, (col, ttl) in enumerate((("debt_to_gdp_pct", "中央条件付き債務/名目GDP(%)"), ("uncovered_to_gdp_pct", "未充当必要額/名目GDP(%)"))):
    for ax, (c, p) in zip(axs[k], PATHS):
        for pol in ("SQ", "F", "N3"):
            d = M[(M.condition == c) & (M.path == p) & (M.risk_case == "BACKGROUND") & (M.policy == pol)]
            ax.plot(d.year, d[col], color=COL[pol], ls=LS[pol], label=pol); rows.append(d[["condition", "path", "policy", "year", col]].rename(columns={col: "value"}).assign(metric=col))
        ax.set_title(f"{PL[(c, p)]}  {ttl}", fontsize=8)
axs[0][0].legend(frameon=False, fontsize=8)
fig.suptitle("F05 財政(中央・BACKGROUND、候補設定=REGIME枠)", fontsize=10, x=0.01, ha="left")
save(fig, "F05_fiscal_background", pd.concat(rows), "実債務・総発行・市場調達能力ではない(条件付き勘定)。未充当は現金不足ではない。")

# F06 sensitivities (C NEGATIVE_M05 COMPOUND): cumulative repairs and backlog
T = pd.read_csv(RES / "Sensitivity_Table.csv")
T = T[(T.risk_case == "COMPOUND")]
order = ["candidate", "REF_FY20", "REF_FY21", "MULT17", "R1", "CAPOFF", "LAG", "REF_FY19", "GDP_LINK", "OFF_FIXED", "RATE1", "RATE2"]
fig, axs = plt.subplots(1, 2, figsize=(11.5, 3.8), sharey=True)
rows = []
for ax, (col, ttl) in zip(axs, (("backlog_2055", "2055年の未復旧残高(兆円・実質)"), ("cumulative_loss_vs_own_background", "累積GDP損失(兆円・実質)"))):
    for i, pol in enumerate(("SQ", "F", "N3")):
        v = [T[(T.scenario == s) & (T.policy == pol)][col].iloc[0] for s in order]
        nc = [not bool(T[(T.scenario == s) & (T.policy == pol)].converged_series.iloc[0]) for s in order]
        ax.scatter(v, np.arange(len(order)) + (i - 1) * .2, color=COL[pol], marker="o", label=pol, s=26, zorder=3, facecolors=[COL[pol] if not n else "white" for n in nc], edgecolors=COL[pol])
        rows += [dict(scenario=s, policy=pol, metric=col, value=vv, nonconverged=n) for s, vv, n in zip(order, v, nc)]
    ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=8); ax.invert_yaxis(); ax.set_title(ttl, fontsize=9)
axs[0].legend(frameon=False, fontsize=8)
fig.suptitle("F06 一因子感度(C NEGATIVE_M05・複合危機。白抜き=未収束の参考値)", fontsize=10, x=0.01, ha="left")
save(fig, "F06_sensitivity_compound", pd.DataFrame(rows), "各シナリオは候補設定から1因子のみ変更。直積は作っていない。")

# F07 household: net cash change per household by quintile 2055 (BACKGROUND, C NEGATIVE_M05)
Q = pd.read_csv(RES / "Household_Quintile_Representative_Years.csv")
fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
rows = []
q = Q[(Q.condition == "C") & (Q.path == "NEGATIVE_M05") & (Q.risk_case == "BACKGROUND") & (Q.year == 2055)]
for ax, (col, ttl, unit) in zip(axs, (("net_cash_change_per_household_man", "政策による現金増減(1世帯当たり)", "万円/世帯・年(名目)"), ("income_real_per_household_man", "世帯所得(実質、1世帯当たり)", "万円/世帯・年"))):
    for i, pol in enumerate(("SQ", "F", "N3")):
        d = q[q.policy == pol].sort_values("quintile")
        ax.plot(d.quintile, d[col], marker="o", color=COL[pol], ls=LS[pol], label=pol); rows.append(d[["condition", "path", "policy", "quintile", col]].rename(columns={col: "value"}).assign(metric=col))
    ax.set_xticks(range(1, 6)); ax.set_xlabel("所得五分位(N3格子セルの集約、各約1,100万世帯)"); ax.set_title(ttl, fontsize=9); ax.set_ylabel(unit)
axs[0].legend(frameon=False, fontsize=8)
fig.suptitle("F07 家計(C NEGATIVE_M05・BACKGROUND・2055年)", fontsize=10, x=0.01, ha="left")
save(fig, "F07_household_quintiles_2055", pd.concat(rows), "29セル=N3所得格子(3政策共通)。未配分残余は別掲(Household_Totals_Annual.csv)。")

# F08 investment total (comparable) and supply headroom
fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
rows = []
for ax, (col, ttl) in zip(axs, (("investment_real_trn", "総投資(実質、F=SQ+増分で再構成)"), ("unmet_cum", "累積未充足需要(実質)"))):
    for pol in ("SQ", "F", "N3"):
        d = M[(M.condition == "C") & (M.path == "NEGATIVE_M05") & (M.risk_case == "BACKGROUND") & (M.policy == pol)]
        ax.plot(d.year, d[col], color=COL[pol], ls=LS[pol], label=pol); rows.append(d[["condition", "path", "policy", "year", col]].rename(columns={col: "value"}).assign(metric=col))
    ax.set_title(ttl, fontsize=9); ax.set_ylabel("兆円(実質)")
axs[0].legend(frameon=False, fontsize=8)
fig.suptitle("F08 投資と供給制約(C NEGATIVE_M05・BACKGROUND)", fontsize=10, x=0.01, ha="left")
save(fig, "F08_investment_supply", pd.concat(rows), "Fの投資列は出力ではSQ比の増分のため、SQ総投資に加算して比較(Verify V06d)。")
print("figures done")
