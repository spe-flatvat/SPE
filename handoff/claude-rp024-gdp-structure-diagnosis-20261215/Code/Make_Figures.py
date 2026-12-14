"""Figures from Results CSVs. Usage: python3 -I Make_Figures.py RESULTS_DIR FIG_DIR"""
import csv, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
R, F = Path(sys.argv[1]), Path(sys.argv[2]); F.mkdir(exist_ok=True)
for f in fm.findSystemFonts():
    if "NotoSansCJK" in f or "Noto Sans CJK" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
cg = list(csv.DictReader(open(R / "GDP_CAGR_Decomposition.csv")))
sk = list(csv.DictReader(open(R / "GDP_Skeleton_SQ_Annual.csv")))
comps = [("c1_nonlabor_path_name_pct", "非労働成長(経路名)", "#2a6fb0", ""), ("c2_nonlabor_risk_residual_pct", "非労働:リスク残差", "#9aa7b4", "//"),
         ("c3_labor_population_pct", "労働:人口", "#d9822b", ""), ("c4_labor_per_population_pct", "労働:人口当たり", "#e8b27a", "//"),
         ("c5_policy_core_labor_diff_pct", "施策コア差(F教育技能)", "#6a8f3a", ""), ("c6_demand_supply_increment_pct", "需要・供給増分", "#7a5aa6", "")]
fig, ax = plt.subplots(figsize=(10, 5.2))
labels = []
x = 0
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    r = [q for q in cg if q["condition"] == c and q["path"] == p and q["policy"] == "SQ"][0]
    pos = neg = 0.0
    for k, name, col, h in comps:
        v = float(r[k])
        if v >= 0:
            ax.bar(x, v, bottom=pos, color=col, hatch=h, edgecolor="white", width=0.55, label=name if x == 0 else None); pos += v
        else:
            ax.bar(x, v, bottom=neg, color=col, hatch=h, edgecolor="white", width=0.55, label=name if x == 0 else None); neg += v
    ax.plot([x - 0.3, x + 0.3], [float(r["real_cagr_log_pct"])] * 2, color="black", lw=2)
    ax.text(x, float(r["real_cagr_log_pct"]) - 0.2 if x==2 else float(r["real_cagr_log_pct"]) - 0.12, f"実質 {float(r['real_cagr_log_pct']):+.2f}%/年", ha="center", va="top", fontsize=10)
    labels.append(f"{c}条件 / {p.replace('NEGATIVE_M05','−0.5%').replace('BASE_1PCT','+1%')}")
    x += 1
ax.axhline(0, color="#444", lw=0.8)
ax.set_xticks(range(3)); ax.set_xticklabels(labels)
ax.set_ylim(-2.1, 1.4); ax.set_ylabel("%/年(2026→2055、対数寄与)"); ax.set_title("SQ 実質GDP成長率の分解(平時BACKGROUND)黒線=実現値")
ax.legend(loc="upper right", fontsize=8, frameon=False, ncol=1)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(F / "Fig1_SQ_real_CAGR_decomposition.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 4.6))
for (c, p), col, nm in ((("C", "NEGATIVE_M05"), "#2a6fb0", "C/−0.5%"), (("C", "BASE_1PCT"), "#d9822b", "C/+1%"), (("A", "NEGATIVE_M05"), "#7a5aa6", "A/−0.5%")):
    rows = [q for q in sk if q["condition"] == c and q["path"] == p]
    ys = [int(q["year"]) for q in rows]; d = [float(q["demand_term_D_SQ"]) for q in rows]
    ax.plot(ys, d, color=col, lw=2); ax.text(ys[-1] + 0.4, d[-1], f"{nm}  {d[-1]:+.1f}", color="black", va="center", fontsize=9)
ax.axhline(0, color="#444", lw=0.8)
ax.set_xlim(2026, 2060); ax.set_ylabel("SQ 需要項 D = 希望需要−コア (兆円)")
ax.set_title("SQの需要項(C4.1共通家計資源補正)は経路で符号が反転する")
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(F / "Fig2_SQ_demand_term.png", dpi=150); plt.close(fig)
