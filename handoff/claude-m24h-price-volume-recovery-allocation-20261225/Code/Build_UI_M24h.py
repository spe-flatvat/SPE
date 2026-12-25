"""M24h viewer: the fixed M24g standalone page (unchanged) plus one section.  Build_UI_M24h.py OUT_HTML  (from the delivery root)."""
import json, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
old = root.parent / "claude-m24g-tax-settlement-price-consistency-20261225/UI/Comparison_M24g_Standalone.html"
D = root / "Data"
cases = pd.concat([pd.read_csv(root / "Config/Cases.csv"), pd.read_csv(root / "Config/Reused_Cases.csv")])
lab = dict(zip(cases.case, cases.label))
dec = pd.read_csv(D / "Decomposition_Measurement_Behaviour_M24h.csv")
dec = [[r.gap, r.behaviour, r.current_measure_quantity_fixed, r.measurement_effect, r.behaviour_effect, r.interaction, r.constant_price_under_behaviour] for r in dec.itertuples()]
V = pd.read_csv(D / "Price_Volume_GDP_Annual_M24h.csv")
cols = ["price_factor", "gdp_nominal", "real_gdp_current", "real_gdp_constant_price", "market_price_index", "market_consumption_nominal", "market_volume_current", "market_volume_constant_price", "desired_nominal", "unmet_nominal"]
price = [dict(label=lab[c], rows=[[int(r.year)] + [round(float(getattr(r, k)), 6) for k in cols] for r in g.itertuples()]) for c, g in V.groupby("case", sort=False)]
C = pd.read_csv(D / "Control_Comparison_M24h.csv")
GN = dict(policy_gap="政策差", separation="共通分離の効果", behaviour="行動仮定の効果", recovery="回収方式の効果", broadening="広基化の追加", m05="−0.5%")
MN = dict(gdp_nominal="名目GDP", real_gdp_current="実質GDP（現行測定）", real_gdp_constant_price="実質GDP（基準価格）", market_consumption_nominal="市場消費（名目）", market_volume_current="市場消費数量（現行）",
          market_volume_constant_price="市場消費数量（基準価格）", market_price_index="消費者価格指数", deflator="GDPデフレーター（現行）", gdp_deflator_constant_price="GDPデフレーター（基準価格）", desired_nominal="希望消費（名目）",
          money_target_unspent="貨幣目標の残り", unmet_nominal="未充足需要", disposable_income="可処分所得", hh_saving="家計貯蓄", tax_accrued="租税の発生", tax_current_cash="租税の当年納付", tax_prior_recovery="租税の過年度回収",
          tax_receivable_close="租税の未収残高", consumption_tax_accrued="消費税（発生）", consumption_tax_cash="消費税（現金）", all_claims_repaid="過年度回収（全債権）", nfc_cash_in="企業の現金受取", nfc_new_unpaid="企業の新規未払",
          nfc_deposit="企業預金", gov_deposit="政府預金", gov_unfunded_central_local="政府資金不足", gov_payable_close="政府未払残高", gov_debt_gg="一般政府債務", hh_cash_resource="家計現金資源", hh_consumption="家計消費（帰属含む）")
cmp = [dict(label=f"{GN[g]}｜{c}", rows=[[MN[r.metric], float(r.value)] for r in s.itertuples()]) for (g, c), s in C.groupby(["group", "comparison"], sort=False)]
Rc = pd.read_csv(D / "Recovery_By_Creditor_M24h.csv")
rec = {}
for k in "QFN":
    sel = [("現行", "G24S" + k), ("名称反転", "H24V" + k), ("比例", "H24A" + k), ("中間+比例", "H24J" + k), ("名目固定+比例", "H24L" + k)]
    m = {n: Rc[Rc.case == c].set_index(["payer", "payee", "item"]).paid for n, c in sel}
    T = pd.DataFrame(m).fillna(0.0); T = T.loc[T.abs().max(axis=1).sort_values(ascending=False).index]
    top = T.head(14); rows = [[f"{p}→{q} {i}"] + [round(float(x), 6) for x in r] for (p, q, i), r in top.iterrows()]
    rows.append(["その他"] + [round(float(x), 6) for x in T.iloc[14:].sum()]); rows.append(["合計"] + [round(float(x), 6) for x in T.sum()])
    rec[k] = dict(cols=[n for n, _ in sel], rows=rows)
K = pd.concat([pd.read_csv(root / "Results/Checks.csv"), pd.read_csv(root / "Results/Static_Tests.csv")]).fillna("")
checks = [dict(id=r.id, title=r.check, status=r.status, value=str(r.value)) for r in K.itertuples()]
checks.append(dict(id="旧", title="M24f O1・O2・O3、R3×2、C3 と M24g事後旧基準", status="FAIL", value="履歴として保持（本件で再判定していない）"))
STOPS = ["エンジンは輸入分を税込購入額の一定割合で記帳するため、消費税率が変わると数量が同じでも海外への支払が変わります。記帳の変更は現金の流れを変えるので行っていません。",
         "基準価格の測定はモデルへ戻していません。企業の期待需要・N3の所得判定・生産能力の判定は現行の実質値のままです（限定STOP）。", "中間反応の弾力性0.5は診断用の値で、実証値でも採用値でもありません。品目別の弾力性は未識別です。",
         "比例回収は同じ支払者・同じ発生年の中だけです。支払者の間や租税とほかの債権の優先順位は変えていません。", "OBSERVED_BASE 0件、構成比は2020年の暫定値。土地・医療自己負担・金融手数料は限定STOP。50:50は未完成。"]
data = dict(dec=dec, price=price, cmp=cmp, rec=rec, checks=checks)
sec = (root / "Code/section.template.html").read_text(encoding="utf-8")
assert sec.count("/*M24H*/") == 1
sec = sec.replace("/*STOPS*/", "".join(f"<li>{s}</li>" for s in STOPS)).replace("/*M24H*/", json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c"))
src = old.read_text(encoding="utf-8"); assert src.count("</main>") == 1
a = src.index("<title>"); b = src.index("</title>")
src = src[:a] + "<title>SPE 政策シミュレーション比較（M24h 価格数量・回収配分）" + src[b:]
src = src.replace("</main>", sec + "</main>")
Path(sys.argv[1]).write_text(src, encoding="utf-8"); print(len(price), "price cases", len(cmp), "comparisons", len(src))
