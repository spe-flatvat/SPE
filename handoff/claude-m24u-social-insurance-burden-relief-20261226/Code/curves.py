"""M24u curves: run from the delivery root after analyze.py.  Python -I -B."""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 11})
Y = list(range(2027, 2056)); H = pd.read_csv("Data/Annual_Comparison_M24u.csv"); T = pd.read_csv("Data/Scheme_Annual_Tracking_M24u.csv")
C = dict(SQ="#2a78d6", F="#eb6834", N3="#1baf7a")
fig, ax = plt.subplots(3, 1, figsize=(7.2, 11), constrained_layout=True)
for pol, target, first, years, label in (("F", .20, 2028, 8, "F 実効2割"), ("N3", .55, 2033, 6, "N3 実効5.5割")):
    ax[0].plot(Y, [100 * (.146 + (target - .146) * min(1, max(0, (t - first + 1) / years))) for t in Y], color=C[pol], lw=2, label=label)
ax[0].plot(Y, [14.6] * len(Y), color=C["SQ"], lw=2, label="現行平均14.6%")
ax[0].set_title("医療の実効窓口負担率（%）", loc="left")
def pay(c): x = T[(T.case == c) & T.scheme.isin(["MED", "LTC"]) & (T.year >= 2027)]; return x.groupby("year").benefit_payable_close.sum().reindex(Y)
for c, label, style in (("TSQ", "固定保険料", "-"), ("URPQ", "全額保険料で改定", "--"), ("UTPQ", "3割国債＋7割保険料", ":")):
    ax[1].plot(Y, pay(c), style, color=C["SQ"], lw=2, label=label)
ax[1].set_title("SQ：医療＋介護基金の未払残高（兆円）", loc="left")
for c, pol, style, label in (("URPQ", "SQ", "-", "SQ"), ("WRPF", "F", "-", "F（施策固有すべて）"), ("WRPN", "N3", "-", "N3（施策固有すべて）")):
    x = H[H.case == c].set_index("year").reindex(Y); ax[2].plot(Y, x.premium_household + x.premium_employer, style, color=C[pol], lw=2, label=label)
ax[2].set_title("保険料 家計＋事業主（兆円、改定あり・賃金転嫁）", loc="left")
for a in ax:
    a.grid(color="#dddddd", lw=.6); a.spines[["top", "right"]].set_visible(False); a.legend(frameon=False, fontsize=10)
fig.savefig("Curves_M24u.png", dpi=130)
