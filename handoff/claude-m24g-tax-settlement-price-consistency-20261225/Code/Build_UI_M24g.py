"""M24g viewer: the fixed M24f standalone page (unchanged) plus one section.  Build_UI_M24g.py OUT_HTML  (from the delivery root)."""
import json, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
old = root.parent / "claude-m24f-static-dynamic-validation-20261225/UI/Comparison_M24f_Standalone.html"
D = root / "Data"
cases = pd.read_csv(root / "Config/Cases.csv").fillna("")
lab = dict(zip(cases.case, cases.label))
G = pd.read_csv(D / "Tax_Claim_Register_M24g.csv")
tax = []
for c, g in G.groupby("case", sort=False):
    a = g.groupby(["year", "item", "kind", "payer"])[["accrued", "current_cash", "prior_recovery", "total_cash", "closing"]].sum().reset_index()
    tax.append(dict(label=lab[c], rows=[[int(r.year), r.item, r.kind, r.payer] + [round(float(x), 6) for x in (r.accrued, r.current_cash, r.prior_recovery, r.total_cash, r.closing)] for r in a.itertuples()]))
NAME = dict(consumption_tax="消費税", corporate_tax="法人税", other_production_tax="その他生産税", income_tax="所得税", employer_contribution="社保（事業主）", household_contribution="社保（家計）")
items = [["ALL", "租税の合計"]] + [[k, NAME.get(k, k)] for k in G["item"].unique()]
payers = [["ALL", "全主体"]] + [[p, p] for p in sorted(G.payer.unique())]
Q = pd.read_csv(D / "Price_Volume_Annual_M24g.csv")
cols = ["price_factor", "cpi_index", "deflator", "desired_nominal", "market_nominal", "market_volume_model", "market_volume_cpi", "gdp_nominal", "real_gdp_model", "real_gdp_cpi_volume"]
price = [dict(label=lab[c], rows=[[int(r.year)] + [round(float(getattr(r, k)), 6) for k in cols] for r in g.itertuples()]) for c, g in Q.groupby("case", sort=False)]
C = pd.read_csv(D / "Control_Comparison_M24g.csv")
GN = dict(policy_gap_current="政策差（現行ルール）", four_cells="ONとOFFの差", separation_under_candidate="共通分離の効果（両方ON下）", policy_gap_candidate="政策差（両方ON）", broadening_under_candidate="広基化の追加", m05_under_candidate="−0.5%分離の効果")
MN = dict(tax_accrued="租税の発生", tax_current_cash="租税の当年納付", tax_prior_recovery="過年度回収", consumption_tax_accrued="消費税（発生）", consumption_tax_cash="消費税（現金）", tax_receivable_close="租税の未収残高",
          household_market_nominal="家計市場購入（名目）", household_market_volume_cpi="同・数量(CPI)", consumer_price_index="消費者価格指数", gdp_deflator="GDPデフレーター", gdp_nominal="名目GDP", real_gdp_model="実質GDP（現行）",
          real_gdp_cpi_volume="実質GDP（CPI数量）", hh_cash_resource="家計現金資源", hh_consumption="家計消費（帰属含む）", nfc_deposit="企業預金", other_claims_repaid="延滞回収（全債権）", gov_unfunded_central_local="政府資金不足", gov_payable_close="政府未払残高", gov_debt_gg="一般政府債務")
cmp = [dict(label=f"{GN[g]}｜{c}", rows=[[MN[r.metric], float(r.value)] for r in s.itertuples()]) for (g, c), s in C.groupby(["group", "comparison"], sort=False)]
E = pd.read_csv(D / "M24f_Factorial_Volume_Remeasure_M24g.csv")
EN = dict(real_gdp_model="実質GDP（現行）", real_gdp_cpi_volume="実質GDP（CPI数量）", gdp_nominal="名目GDP", household_volume_model="家計市場数量（現行）", household_volume_cpi="家計市場数量（CPI）")
re = [dict(label=f"{'分離（税収維持）' if g == 'separation_HOLD' else '広基化'}｜{p}", rows=[[EN[r.metric], float(r.total), float(r.tax_only), float(r.price_only), float(r.interaction)] for r in s.itertuples()]) for (g, p), s in E.groupby(["group", "policy"], sort=False)]
O = pd.read_csv(D / "Old_Criteria_Under_Candidate_M24g.csv").fillna("")
K = pd.read_csv(root / "Results/Checks.csv").fillna("")
checks = [dict(id=r.id, title=r.check, status=r.status, value=str(r.value)) for r in K.itertuples()]
checks += [dict(id=f"{r.check}（事後）", title=f"旧基準・{r.rule}", status=r.status, value=f"{r.n_years}年, max {r.max_excess}") for r in O.itertuples()]
STOPS = ["租税の回収は既存機構に接続済みですが、納税主体の年末現金がないため回収できません。順位・資金を変えない改善候補はありません（限定STOP）。",
         "同じ発生年の債権は受取主体の名称順（CLRがGOVより先）。根拠のある順位ではなく、変更は未裁定です。",
         "消費者価格で需要・生産を数量化するネイティブ均衡は、価格差の所得帰属が未定義のため限定STOP。", "比較基準・現金ゲート・配分順位・50:50は変更していません。",
         "OBSERVED_BASE 0件、構成比は2020年の暫定値。土地・医療自己負担・金融手数料は限定STOP。N3の「前年の危機」は未接続。"]
data = dict(tax=tax, items=items, payers=payers, price=price, cmp=cmp, re=re, checks=checks)
sec = (root / "Code/section.template.html").read_text(encoding="utf-8")
assert sec.count("/*M24G*/") == 1
sec = sec.replace("/*STOPS*/", "".join(f"<li>{s}</li>" for s in STOPS)).replace("/*M24G*/", json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c"))
src = old.read_text(encoding="utf-8"); assert src.count("</main>") == 1
a = src.index("<title>"); b = src.index("</title>")
src = src[:a] + "<title>SPE 政策シミュレーション比較（M24g 租税債権・価格整合）" + src[b:]
src = src.replace("</main>", sec + "</main>")
Path(sys.argv[1]).write_text(src, encoding="utf-8"); print(len(tax), "tax cases", len(price), "price cases", len(cmp), "comparisons", len(src))
