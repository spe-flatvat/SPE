"""Annual curves of the main cases.  curves.py   (from the delivery root)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
plt.rcParams["font.family"] = "Noto Sans CJK JP"
a = pd.read_csv("Data/Annual_Comparison_M24t.csv")
a["premiums"] = a.premium_household + a.premium_employer
a["assets"] = a.pension_domestic_bond_pool_close + a.social_funds_deposits_close
series = [("TSQ", "SQ（共通接続）", "#2a78d6", "-"), ("TSF", "F（共通接続）", "#eb6834", "-"), ("TAT4F", "F＋保険料軽減40%・国庫", "#eb6834", "--"),
          ("TSN", "N3（共通接続）", "#1baf7a", "-"), ("TN7N", "N3＋75歳移行", "#1baf7a", "--")]
panels = [("real_gdp", "実質GDP"), ("nominal_gdp", "名目GDP"), ("household_consumption", "家計消費"), ("premiums", "社会保険料"),
          ("public_funding", "公費・政府から基金へ"), ("benefit_total", "給付"), ("social_funds_payables_close", "基金の未払残高"), ("assets", "基金預金＋年金国内債券")]
fig, ax = plt.subplots(4, 2, figsize=(9, 12), dpi=130)
for x, (col, title) in zip(ax.flat, panels):
    for case, label, color, dash in series:
        z = a[a.case == case].sort_values("year")
        x.plot(z.year, z[col], color=color, linestyle=dash, linewidth=1.8, label=label)
    x.set_title(title + "（兆円）", fontsize=11)
    x.grid(True, color="#e5e5e5", linewidth=.6)
    for s in ("top", "right"):
        x.spines[s].set_visible(False)
h, l = ax.flat[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=10)
fig.tight_layout(rect=(0, 0, 1, .95))
fig.savefig("Curves_M24t.png")
