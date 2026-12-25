"""M24i viewer: the fixed M24h standalone page (unchanged) plus one section.  Build_UI_M24i.py OUT_HTML  (from the delivery root)."""
import json, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
old = root.parent / "claude-m24h-price-volume-recovery-allocation-20261225/UI/Comparison_M24h_Standalone.html"
D = root / "Data"
cases = pd.concat([pd.read_csv(root / "Config/Cases.csv", keep_default_na=False), pd.read_csv(root / "Config/Reused_Cases.csv", keep_default_na=False)])
V = pd.read_csv(D / "Price_Volume_GDP_Annual_M24i.csv").set_index(["case", "year"])
T = pd.read_csv(D / "Import_Tax_Credit_Unpaid_M24i.csv").set_index(["case", "year"])
E = pd.read_csv(D / "External_Fund_Flow_M24i.csv").set_index(["case", "year"])
A = pd.read_csv(D / "Annual_Comparison_M24i.csv").set_index(["case", "year"])
S = pd.read_csv(D / "Tax_Receivable_M24i.csv").set_index(["case", "year"])
years = list(range(2027, 2056))
def col(t, c, k): return [None if pd.isna(x) else round(float(x), 4) for x in t.loc[c].loc[years, k]]
combo = {}
for r in cases.itertuples():
    if r.profile in ("REGRESSION", "REPEAT", "IMPORT_REBATE") or r.base != "NONE" or float(r.growth) != 0: continue
    k = "|".join([r.case[-1] if not r.case.startswith(("I24BN", "I24CN")) else "N", str(int(r.imports)), r.feedback, {0.0: "0", 0.5: "0.5", 1.0: "1"}[float(r.eps)], r.recovery])
    assert k not in combo, (k, r.case)
    c = r.case
    combo[k] = dict(case=c, gdp=col(V, c, "gdp_nominal"), real_c=col(V, c, "real_gdp_constant_price"), real_o=col(V, c, "real_gdp_current"), nx=col(E, c, "net_exports"), imports=col(E, c, "import_payment_accrued"),
                    itax=col(T, c, "import_tax_accrued"), vat=col(T, c, "consumption_tax_total"), debt=col(A, c, "gov_debt_gg"), unfunded=col(A, c, "gov_unfunded_central_local"), taxrec=col(S, c, "closing"),
                    cons=col(V, c, "market_volume_constant_price"), nfc=col(E, c, "nfc_deposit"), gov=col(E, c, "gov_deposit"))
metrics = [["gdp", "名目GDP"], ["real", "実質GDP"], ["cons", "市場消費数量（基準価格）"], ["nx", "純輸出"], ["imports", "海外への輸入支払"], ["itax", "輸入消費税"], ["vat", "消費税"], ["debt", "一般政府債務"], ["unfunded", "政府資金不足"], ["nfc", "企業預金"], ["gov", "政府預金"]]
dec = pd.read_csv(D / "Decomposition_M24i.csv")
dec = [[r.gap, r.behaviour, r.current_current_measure, r.measurement_effect, r.import_separation_effect, r.internal_connection_effect, r.end] for r in dec.itertuples()]
C = pd.read_csv(D / "Control_Comparison_M24i.csv")
GN = dict(policy_gap="政策差", **{"import": "輸入分離の効果"}, feedback="内部接続の効果", feedback_split="接続の内訳", behaviour="行動仮定の効果", recovery="回収方式の効果", interaction="交互作用", other="その他")
MN = dict(gdp_nominal="名目GDP", real_gdp_current="実質GDP（現行測定）", real_gdp_constant_price="実質GDP（基準価格）", market_consumption_nominal="市場消費（名目）", market_volume_constant_price="市場消費数量（基準価格）",
          market_price_index="消費者価格指数", deflator="デフレーター", gdp_deflator_constant_price="GDPデフレーター（基準価格）", unmet_nominal="未充足需要", disposable_income="可処分所得", hh_saving="家計貯蓄",
          household_import_payment="家計分の海外支払", tax_wedge_in_foreign_payment="海外支払に混じる税相当", import_tax_accrued="輸入消費税（発生）", import_tax_paid="輸入消費税（納付）", import_tax_unpaid="輸入消費税（未納）",
          domestic_tax_accrued="国内消費税（控除後・発生）", consumption_tax_total="消費税合計", imports_M="輸入（GDP）", exports_X="輸出", net_exports="純輸出", import_unpaid="輸入代金の未払", row_claims_on_domestic="海外の対国内債権",
          nfc_deposit="企業預金", gov_deposit="政府預金", row_deposit="海外部門預金", standard_rate="標準税率", tax_accrued="租税の発生", tax_current_cash="租税の当年納付", tax_prior_recovery="租税の過年度回収",
          tax_receivable_close="租税の未収残高", all_claims_repaid="過年度回収（全債権）", nfc_cash_in="企業の現金受取", nfc_new_unpaid="企業の新規未払", gov_unfunded_central_local="政府資金不足", gov_payable_close="政府未払残高",
          gov_debt_gg="一般政府債務", hh_cash_resource="家計現金資源", nfc_capex="企業投資")
cmp = [dict(label=f"{GN[g]}｜{c}", rows=[[MN[r.metric], float(r.value)] for r in s.itertuples()]) for (g, c), s in C.groupby(["group", "comparison"], sort=False)]
K = pd.concat([pd.read_csv(root / "Results/Checks.csv"), pd.read_csv(root / "Results/Static_Tests.csv")]).fillna("")
checks = [dict(id=r.id, title=r.check, status=r.status, value=str(r.value)) for r in K.itertuples()]
checks.append(dict(id="旧", title="M24f O1・O2・O3、R3×2、C3 と M24g事後旧基準", status="FAIL", value="履歴として保持（本件で再判定していない）"))
STOPS = json.loads((root / "Code/stops.json").read_text(encoding="utf-8"))
data = dict(combo=combo, years=years, metrics=metrics, dec=dec, cmp=cmp, checks=checks)
sec = (root / "Code/section.template.html").read_text(encoding="utf-8")
assert sec.count("/*M24I*/") == 1
sec = sec.replace("/*STOPS*/", "".join(f"<li>{s}</li>" for s in STOPS)).replace("/*M24I*/", json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c"))
src = old.read_text(encoding="utf-8"); assert src.count("</main>") == 1
a = src.index("<title>"); b = src.index("</title>")
src = src[:a] + "<title>SPE 政策シミュレーション比較（M24i 輸入決済・内部判定）" + src[b:]
src = src.replace("</main>", sec + "</main>")
Path(sys.argv[1]).write_text(src, encoding="utf-8"); print(len(combo), "combos", len(cmp), "comparisons", len(src))
