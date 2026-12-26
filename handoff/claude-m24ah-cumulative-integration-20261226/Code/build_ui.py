#!/usr/bin/env python3
"""build_ui.py DELIVERY_DIR   -> DELIVERY_DIR/UI/Comparison_M24ah_Standalone.html (single file, no network).  python3 -I -B."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

root = Path(sys.argv[1]); D = root/"Data"
a = pd.read_csv(D/"Annual_Comparison.csv"); z = pd.read_csv(D/"Activation_Ledger.csv")
rates = pd.read_csv(D/"Applied_Rates.csv"); cons = pd.read_csv(D/"Constraint_Years.csv").fillna("")
YEARS = list(range(2027, 2056))
M = [  # key, label, unit, kind, multiplier, digits
 ("real_gdp_constant_price","実質GDP（固定価格）","兆円","flow",1,1), ("nominal_gdp","名目GDP","兆円","flow",1,1),
 ("household_consumption_nominal","家計消費（名目）","兆円","flow",1,1), ("household_consumption_volume","家計消費（実質）","兆円","flow",1,1),
 ("household_cash_disposable","家計の現金所得（可処分）","兆円","flow",1,1), ("household_deposit_end","家計預金（年末）","兆円","stock",1,1),
 ("income_tax_accrued","所得税","兆円","flow",1,1), ("consumption_tax_accrued","消費税","兆円","flow",1,1),
 ("corporate_tax_accrued","法人税","兆円","flow",1,1), ("other_tax_accrued","その他の税","兆円","flow",1,1),
 ("tax4_to_nominal_gdp","4税合計／名目GDP","%","stock",100,1), ("social_contributions_accrued","社会保険料","兆円","flow",1,1),
 ("social_cash_benefits","社会保障の現金給付","兆円","flow",1,1), ("social_in_kind_benefits","社会保障の現物給付","兆円","flow",1,1),
 ("government_transfer_to_social_security","社会保険への公費","兆円","flow",1,1),
 ("government_debt","政府総債務（年末）","兆円","stock",1,0), ("government_net_debt_of_deposit","政府純債務＝総債務−政府預金","兆円","stock",1,0),
 ("government_deposit_end","政府預金（国・地方、年末）","兆円","stock",1,1), ("government_unpaid_end","政府の未払（年末）","兆円","stock",1,1),
 ("bond_new_issuance","国債の新規発行","兆円","flow",1,1), ("bond_redemption","国債の償還（借換の縮減）","兆円","flow",1,1),
 ("interest_paid_government","政府の利払い","兆円","flow",1,1), ("firm_investment_nominal","企業投資（名目）","兆円","flow",1,1),
 ("nfc_deposit_end","企業預金（年末）","兆円","stock",1,1), ("nfc_credit_approved","企業の新規信用","兆円","flow",1,1),
 ("row_unpaid_payable_close","ROW（海外部門）の未払（年末）","兆円","stock",1,0), ("employed_persons","就業者","万人","stock",1e-4,0)]
SC = [  # key, label, {policy: case}, n3only
 ("main","統合（基本）",("SQ","F","N3"),False), ("nr","償還なし",("SQ_NR","F_NR","N3_NR"),False),
 ("ef","事業主負担の増減は企業に帰着",("SQ_EF","F_EF","N3_EF"),False), ("grw","未識別現物給付13.8兆円＝GRW配分",("SQ_GRW","F_GRW","N3_GRW"),False),
 ("m3","N3のみ：手元資金3か月",("SQ","F","N3_M3"),True), ("cst","N3のみ：法人税率14.66%",("SQ","F","N3_CST"),True),
 ("c20","N3のみ：法人税率（実効）20%",("SQ","F","N3_C20"),True), ("half","N3のみ：所得課税の適用50%",("SQ","F","N3_HALF"),True),
 ("noinc","N3のみ：混合所得・配当を課税しない",("SQ","F","N3_NOINC"),True)]
def arr(case, key, mult):
    s = a[a.case==case].set_index("year").reindex(YEARS)[key]*mult
    return [None if pd.isna(v) else round(float(v), 4) for v in s]
cases = sorted({c for _,_,cs,_ in SC for c in cs} | {p+s for p in ("SQ","F","N3") for s in ("_AE","_AF")} | {"N3_AG"})
series = {c: {k: arr(c,k,m) for k,_,_,_,m,_ in M} for c in cases}

RY = [2027, 2030, 2033, 2040, 2045, 2055]
def rate_rows():
    def cell(p, y, col, mult=100, digits=1):
        v = rates[(rates.case==p)&(rates.year==y)][col].iloc[0]
        return "—" if pd.isna(v) else f"{v*mult:.{digits}f}"
    spec = [("消費税 標準（%）","consumption_rate_standard",100,0), ("消費税 食料品（%）","consumption_rate_food",100,1),
            ("現行所得税の実効率（%）","income_tax_existing_effective",100,1), ("N3所得課税への移行率（%）","n3_transition",100,0),
            ("法人税の実効負担率（%）","corporate_effective_rate",100,1), ("社会保険料の軽減額・家計分（兆円）","household_premium_relief_amount",1,1),
            ("医療の窓口負担率（%）","patient_share",100,1), ("年金受給者数の現行比（%）","pension_recipient_ratio",100,1)]
    return [{"label":lab, "values":{p:[cell(p,y,col,mult,dg) for y in RY] for p in ("SQ","F","N3")}} for lab,col,mult,dg in spec]

def first(case, col, below=None):
    s = z[z.case==case].set_index("year")[col]
    on = s.index[(s < below)] if below is not None else s.index[s.abs()>1e-12]
    return f"{int(on.min())}年から" if len(on) else "なし"
ACT = [("非課税分離（教育・賃貸・金融の区分。SQは税収中立）", "exempt_EDU_base_separated", None),
       ("F：医療の広基化", "F_medical_net_payable", None), ("F：教育の広基化", "F_broadening_EDU_net_payable", None),
       ("F：住宅賃貸の広基化", "F_broadening_RENT_net_payable", None), ("社会保険料の軽減（家計）", "household_premium_relief", None),
       ("医療の窓口の追加負担", "patient_extra_paid_by_household", None), ("N3：給与への30%課税", "N3_income_tax_WAGE", None),
       ("N3：混合所得への30%課税", "N3_base_mixed_income", None), ("N3：配当への20%課税", "N3_base_dividends", None),
       ("N3：年金の開始年齢引上げ", "pension_recipient_ratio", 1-1e-12), ("国債の償還（借換の縮減）", "surplus_redemption", None)]
activation = [{"label":lab, "values":[first(p,col,bel) for p in ("SQ","F","N3")]} for lab,col,bel in ACT]
NOT = [["F：増収の50:50配分と発動基準","未接続"],["F：法人税23%・防衛付加税の引上げ・ハイパー償却","未接続（率が未定義、または別の概念）"],
       ["F：就業者負担軽減支援金・9.3の条項","未接続"],["N3：法人所得20%（正式接続）","限定STOP（感度のみ）"],["N3：配当性向・投資条件の16%優遇","未接続（分母が未定義）"],
       ["N3：相続・贈与40%","未接続"],["N3：譲渡益・家賃への課税","未接続（額を識別できない）"],["N3：就業支援などの定量のない措置","未接続"],
       ["半官営保険・現物給付の再設計・自己負担／介護／土地の分離","未接続"],["行動反応（税率による就労・消費の変化）","設定していない"]]

def span(text):
    if text == "" or (isinstance(text,float) and np.isnan(text)): return "なし"
    ys = sorted(int(float(x)) for x in str(text).split(";") if x != "")
    out, s = [], None
    for y in ys:
        if s is None: s = p = y
        elif y == p+1: p = y
        else: out.append((s,p)); s = p = y
    out.append((s,p))
    return "、".join(f"{u}" if u==v else f"{u}–{v}" for u,v in out)+"年"
c = cons.set_index("case")
def cv(p, k): return span(c.loc[p].get(k, ""))
constraints = [{"label":lab, "values":[cv(p,k) for p in ("SQ","F","N3")]} for lab,k in (
    ("政府の未払がある年","government_unpaid_years"), ("需要が供給能力を下回る年","demand_constrained_years"),
    ("償還が銀行の保有国債の上限で抑えられた年","redemption_cap_binds_years"), ("消費税率が予定より低い年（N3の審査）","n3_vat_below_plan_years"))]
constraints.insert(0, {"label":"供給能力が制約した年数（29年中）","values":[f"{int(c.loc[p].supply_binds_years)}年" for p in ("SQ","F","N3")]})
constraints.append({"label":"反復回数の最大（上限1800）","values":[str(int(c.loc[p].max_iterations)) for p in ("SQ","F","N3")]})

def at(case, key, y=None, mult=1):
    s = a[a.case==case].set_index("year")[key]*mult
    return round(float(s.sum() if y is None else s[y]), 1)
versions = []
for lab, key, y in (("実質GDP 2055年","real_gdp_constant_price",2055), ("名目GDP 2055年","nominal_gdp",2055), ("政府総債務 2055年","government_debt",2055),
                    ("家計預金 2055年","household_deposit_end",2055), ("所得税 累計","income_tax_accrued",None), ("消費税 累計","consumption_tax_accrued",None)):
    versions.append({"label":lab, "values":{p:[at(p+"_AE",key,y), at(p+"_AF",key,y), at("N3_AG" if p=="N3" else p+"_AF",key,y), at(p,key,y)] for p in ("SQ","F","N3")}})

data = {"years":YEARS, "metrics":[{"key":k,"label":l,"unit":u,"kind":kd,"digits":dg} for k,l,u,kd,_,dg in M],
        "scenarios":[{"key":k,"label":l,"cases":dict(zip(("SQ","F","N3"),cs)),"n3only":n} for k,l,cs,n in SC],
        "series":series, "rateYears":RY, "rates":rate_rows(), "activation":activation, "notConnected":NOT, "constraints":constraints, "versions":versions}
tpl = (Path(__file__).parent/"ui.template.html").read_text(encoding="utf-8")
html = tpl.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",",":"), allow_nan=False).replace("</","<\\/"))
(root/"UI").mkdir(exist_ok=True); (root/"UI/Comparison_M24ah_Standalone.html").write_text(html, encoding="utf-8")
print(len(html), len(cases))
