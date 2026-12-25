"""Build the M24f viewer: the fixed M24e standalone page (unchanged) plus one section.  Build_UI_M24f.py OUT_HTML  (from the delivery root)."""
import json, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
old = root.parent / "claude-m24e-taxbase-statistics-integration-20261225/UI/Comparison_M24e_Standalone.html"
D = root / "Data"
C = pd.read_csv(root / "Results/Checks.csv").fillna("")
JA = {"S1": "独立税率表と実行税率", "S2": "静的上限（固定B0・毎年）", "S3": "独立式とエンジン関数（固定B0）", "D1": "独立式と台帳の税額", "D2": "同一基盤の上限（各ケースのB）", "D2b": "調整額の独立計算", "C1": "購入額と家計消費の台帳", "C2": "発生＝現金＋未納",
      "C3": "現金納付＝取引表（事前の想定誤り）", "C4": "発生＝財政の税源集計", "A1": "静的上限（累計）", "A2": "分解の閉じ（年次・累計）", "O1": "旧M24c Y3b（基準不変）", "O2": "旧M24c Y4b（基準不変）", "O3": "旧M24e X8（基準不変）", "E1": "N3判定の独立再計算", "C3s": "事後診断：取引表は発生額", "C3c": "事後診断：未納は請求権に繰越"}
checks = [dict(group=r.group, id=r.id, title=JA.get(r.id, "SQ切替の配線（事前想定誤り）" if r.id.startswith("R3_") else "事後診断：差は内訳列のみ" if r.id.startswith("R3s") else r.check), status=r.status, value=str(r.value)) for r in C.itertuples() if r.group in ("O", "S", "D", "C", "A", "E", "P") or r.id.startswith("R3_")]
names = {"separation_HOLD": "分離の効果（税収維持）", "separation_TRUE": "分離の効果（減収直接反映）", "broadening_HOLD": "F広基化の追加", "gap_before": "政策差・分離前", "gap_HOLD": "政策差・分離後（税収維持）",
         "gap_TRUE": "政策差・分離後（減収直接反映）", "gap_HOLD_broad": "政策差・分離＋広基化", "rebate": "還元の追加", "separation_HOLD_M05": "分離の効果 −0.5%", "M24c_EDU_0": "M24c教育上限 0%", "M24c_EDU_M05": "M24c教育上限 −0.5%"}
lines = []
K = [("std", "標準税率部分"), ("food", "軽減・食料部分"), ("separated", "非課税の分離"), ("moved", "SQ残余への移管"), ("broad_out", "広基化の産出税"), ("broad_credit", "広基化の仕入控除")]
lines += [("direct_" + k, "直接", l) for k, l in K]
lines += [("base_price_deflator", "基盤", "物価（デフレーター）"), ("base_price_factor", "基盤", "価格係数"), ("base_price_interaction", "基盤", "物価×価格係数"), ("base_quantity", "基盤", "実質数量"), ("base_price_x_quantity", "基盤", "価格×数量")]
lines += [("cross_" + k, "交差", l) for k, l in K]
lines += [("held_change", "その他", "残余（held）の差"), ("medical_change", "その他", "医療広基化の税"), ("residual_unexplained", "残差", "未説明残差")]
A = pd.read_csv(D / "Decomposition_Annual_M24f.csv"); comps = []
cols = [k for k, _, _ in lines] + ["difference"]
for (kind, pol), g in A.groupby(["comparison", "policy"], sort=False):
    v = {str(int(r.year)): {k: round(float(getattr(r, k)), 8) for k in cols} for r in g.itertuples()}
    v["sum"] = {k: round(float(g[k].sum()), 8) for k in cols}
    comps.append(dict(label=f"{names[kind]}｜{pol}", values=v))
F = pd.read_csv(D / "Factorial_Summary_M24f.csv")
mn = {"consumption_tax_accrued": "消費税（発生）", "consumption_tax_cash": "消費税（現金）", "gross_household_market": "家計市場購入額", "real_household_market": "同・実質", "gdp_nominal": "名目GDP", "gdp_real": "実質GDP",
      "hh_cash_resource": "家計現金資源", "hh_consumption": "家計消費（帰属含む）", "gov_unfunded_central_local": "政府資金不足", "gov_payable_close": "政府未払残高", "gov_debt_gg": "一般政府債務"}
fn = {"separation_HOLD": "分離（税収維持）", "separation_TRUE": "分離（減収直接反映）", "broadening": "広基化", "separation_HOLD_M05": "分離 −0.5%"}
factor = []
for (g, p), s in F.groupby(["group", "policy"], sort=False):
    rows = []
    for m, l in mn.items():
        q = s[s.metric == m].set_index("effect").cumulative
        rows.append([l, round(float(q["total"]), 6), round(float(q["tax_only"]), 6), round(float(q["price_only"]), 6), round(float(q["interaction"]), 6)])
    factor.append(dict(label=f"{fn[g]}｜{p}", rows=rows))
S = pd.read_csv(D / "Static_Test_Cumulative_M24f.csv")
static = [[r.test, float(r.static_adjustment), float(r.static_bound)] for r in S.itertuples()]
T = pd.read_csv(D / "N3_Review_Trace_M24f.csv")
cl = {r.case: r.label for r in pd.read_csv(root / "Config/Cases.csv").itertuples()}
n3 = [dict(label=cl[c], rows=[[int(r.year), None if pd.isna(r.growth) else float(r.growth), r.decision, float(r.executed_rate)] for r in g.itertuples() if 2030 <= r.year <= 2045]) for c, g in T.groupby("case", sort=False)]
data = dict(checks=checks, comps=comps, lines=lines, years=list(range(2027, 2056)), factor=factor, static=static, n3=n3)
sec = (root / "Code/section.template.html").read_text(encoding="utf-8")
assert sec.count("/*M24F*/") == 1
sec = sec.replace("/*M24F*/", json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c"))
src = old.read_text(encoding="utf-8"); assert src.count("</main>") == 1
src = src.replace("</main>", sec + "</main>").replace("<title>SPE 政策シミュレーション比較（成長経路・成立法・F要因分解）</title>", "<title>SPE 政策シミュレーション比較（M24f 検査分離・寄与分解）</title>")
Path(sys.argv[1]).write_text(src, encoding="utf-8"); print(len(comps), "comparisons", len(factor), "factorials", len(n3), "n3 cases", len(src))
