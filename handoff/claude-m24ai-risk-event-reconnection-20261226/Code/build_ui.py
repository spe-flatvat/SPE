#!/usr/bin/env python3
"""build_ui.py DELIVERY_DIR M24AH_DELIVERY_DIR -> DELIVERY_DIR/UI/Comparison_M24ai_Standalone.html (single file, no network).
Run with python3 -I -B.  M24AH_DELIVERY_DIR is the fixed delivery f8d70da2 handoff/claude-m24ah-cumulative-integration-20261226."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

root, old = Path(sys.argv[1]), Path(sys.argv[2])
D, O = root/"Data", old/"Data"
new = pd.read_csv(D/"Annual_Comparison.csv"); eff = pd.read_csv(D/"Event_Effects.csv", keep_default_na=False)
cum = pd.read_csv(D/"Cumulative_Loss.csv"); strict = pd.read_csv(D/"Strict_Runs.csv"); ky = pd.read_csv(D/"Constraint_Years.csv").fillna("")
a = pd.read_csv(O/"Annual_Comparison.csv"); z = pd.read_csv(O/"Activation_Ledger.csv")
rates = pd.read_csv(O/"Applied_Rates.csv"); cons = pd.read_csv(O/"Constraint_Years.csv").fillna("")
YEARS = list(range(2027, 2056)); POL = ("SQ","F","N3")
M = [  # key, label, unit, kind, multiplier, digits, M24ah column(s)
 ("real_gdp","実質GDP（固定価格）","兆円","flow",1,1,"real_gdp_constant_price"), ("capacity","供給能力（実質）","兆円","flow",1,1,"capacity"),
 ("nominal_gdp","名目GDP","兆円","flow",1,1,"nominal_gdp"), ("consumption_volume","家計消費（実質）","兆円","flow",1,1,"household_consumption_volume"),
 ("consumption_nominal","家計消費（名目）","兆円","flow",1,1,"household_consumption_nominal"), ("consumption_deflator","消費の価格指数","指数","stock",100,1,"DEFL"),
 ("household_cash_income","家計の現金所得（名目）","兆円","flow",1,1,"household_cash_disposable"), ("household_cash_income_real","家計の現金所得（実質）","兆円","flow",1,1,"REAL"),
 ("household_deposit","家計預金（年末）","兆円","stock",1,1,"household_deposit_end"), ("tax_total","税（4税合計）","兆円","flow",1,1,"TAX"),
 ("social_contributions","社会保険料","兆円","flow",1,1,"social_contributions_accrued"), ("government_debt","政府総債務（年末）","兆円","stock",1,0,"government_debt"),
 ("government_net_debt","政府純債務（年末）","兆円","stock",1,0,"government_net_debt_of_deposit"), ("government_unpaid","政府の未払（年末）","兆円","stock",1,1,"government_unpaid_end"),
 ("government_deposit","政府預金（年末）","兆円","stock",1,1,"government_deposit_end"), ("government_bond_issuance","国債の新規発行","兆円","flow",1,1,"bond_new_issuance"),
 ("government_interest","政府の利払い","兆円","flow",1,1,"interest_paid_government"), ("investment_real","固定資本形成（実質）","兆円","flow",1,1,"formation_real"),
 ("capital_close","資本ストック（年末・実質）","兆円","stock",1,0,"capital_close"), ("firm_investment_nominal","企業投資（名目）","兆円","flow",1,1,"firm_investment_nominal"),
 ("government_investment_nominal","政府投資（名目）","兆円","flow",1,1,None), ("employed_persons","就業者","万人","stock",1e-4,0,"employed_persons"),
 ("row_unpaid","ROW（海外部門）の未払（年末）","兆円","stock",1,0,"row_unpaid_payable_close"), ("unpaid_all_sectors","全部門の未払（年末）","兆円","stock",1,0,"unpaid_claims_close_all_sectors"),
 ("fin_sector_cash","金融部門の現金（年末）","兆円","stock",1,1,None)]

def clean(s, mult):
    return [None if pd.isna(v) else round(float(v)*mult, 6) for v in s]

series = {}
for (sc, p), g in new.groupby(["scenario","policy"]):
    g = g.set_index("year").reindex(YEARS)
    series[f"{sc}_{p}"] = {k: clean(g[k], m) for k,_,_,_,m,_,_ in M}
OLD_SC = [("nr","償還なし",("SQ_NR","F_NR","N3_NR"),"国債の償還を入れない。"), ("ef","事業主負担の増減は企業に帰着",("SQ_EF","F_EF","N3_EF"),""),
 ("grw","未識別現物給付13.8兆円＝GRW配分",("SQ_GRW","F_GRW","N3_GRW"),""), ("m3","N3のみ：手元資金3か月",("SQ","F","N3_M3"),"N3だけを変える。"),
 ("cst","N3のみ：法人税率14.66%",("SQ","F","N3_CST"),"N3だけを変える。"), ("c20","N3のみ：法人税率（実効）20%",("SQ","F","N3_C20"),"N3だけを変える。"),
 ("half","N3のみ：所得課税の適用50%",("SQ","F","N3_HALF"),"N3だけを変える。"), ("noinc","N3のみ：混合所得・配当を課税しない",("SQ","F","N3_NOINC"),"N3だけを変える。")]
for case in sorted({c for _,_,cs,_ in OLD_SC for c in cs}):
    g = a[a.case==case].set_index("year").reindex(YEARS)
    deflator = g.household_consumption_nominal/g.household_consumption_volume
    derived = {"DEFL": deflator, "REAL": g.household_cash_disposable/deflator,
               "TAX": g[["income_tax_accrued","consumption_tax_accrued","corporate_tax_accrued","other_tax_accrued"]].sum(axis=1, min_count=4)}
    series["H_"+case] = {k: ([None]*len(YEARS) if src is None else clean(derived[src] if src in derived else g[src], m)) for k,_,_,_,m,_,src in M}

SUPP = "復旧の公費（計画の半分）を政府の固定資本形成に入れる。民間負担分は支払い手が未定義で未接続。物価ショックは資本財の価格にも入れる。金融部門は年内の支払いの残りの範囲でROW債を買う。"
TW_T = "2027年に台湾有事（損失5%を5年で回復、物価+5ポイント、資本毀損27.8兆円、修復2028–32年）。"
NK_T = "2031年に南海トラフ（損失10%を20年で回復、資本毀損100.2兆円、修復2032–48年）。"
BG_T = "地域災害（2029年から3年ごと−1%）と気候災害（2028年から隔年−0.5%）。各1年。"
tw, nk, nk2 = [2027,2031,"台湾"], [2031,2050,"南海"], [2031,2050,"南海",11]
EV = {"NONE":("平時（イベントなし）","peace",[],"リスクイベントなし。M24ahと全CSV一致。"),
 "BG":("背景ショック（災害・気候）","main",[],BG_T+"金融部門は支払いの残りの範囲でROW債を買う（このケースでは働かない）。"),
 "TW":("台湾有事2027","main",[tw],TW_T+"背景ショックを含む。"+SUPP), "NK":("南海トラフ2031","main",[nk],NK_T+"背景ショックを含む。"+SUPP),
 "CP":("複合（台湾＋南海）","main",[tw,nk2],TW_T+NK_T+"背景ショックを含む。"+SUPP),
 "TWQ":("台湾：投資価格へ未接続","sens",[tw],"台湾有事で、物価ショックを資本財の価格に入れない場合（投資の実質額が大きく出る）。"),
 "CPQ":("複合：投資価格へ未接続","sens",[tw,nk2],"複合で、物価ショックを資本財の価格に入れない場合。"),
 "CPX":("複合：復旧の公費なし","sens",[tw,nk2],"複合で、復旧の公費を入れない（資本の修復はそのまま）。"),
 "CPFZ":("複合：N3消費税の危機凍結","sens",[tw,nk2],"N3のみ。発生の翌年に、既存の消費税審査の「前年の危機」を立てる。結果は複合と同じ。")}
scenarios = [{"key":k,"label":l,"group":g,"bands":b,"note":n,"cases":{p:f"{k}_{p}" for p in POL if f"{k}_{p}" in series}} for k,(l,g,b,n) in EV.items()]
scenarios += [{"key":k,"label":l,"group":"psens","bands":[],"note":"平時の感度（M24ahの固定値）。"+n,"cases":{p:"H_"+c for p,c in zip(POL,cs)}} for k,l,cs,n in OLD_SC]

def pct(v): return f"{v*100:+.2f}%"
def signed(v, d=1): return f"{0.0 if abs(v)<0.5*10**-d else v:+,.{d}f}"
effects = {}
for sc in [k for k in EV if k!="NONE"]:
    effects[sc] = {}
    for ref in ("NONE","BG"):
        if sc==ref: continue
        labels, values = [], {}
        for p in [p for p in POL if f"{sc}_{p}" in series]:
            e = eff[(eff.scenario==sc)&(eff.policy==p)&(eff.versus==ref)].set_index("metric")
            c = cum[(cum.scenario==sc)&(cum.policy==p)&(cum.versus==ref)].set_index("metric")
            rows = []
            for m,lab in (("real_gdp","実質GDP"),("consumption_volume","家計消費（実質）"),("household_cash_income_real","実質の現金所得"),("investment_real","固定資本形成")):
                x = e.loc[m]; r = str(x.recovery_year)
                rows += [(lab+"：最大の下落", pct(float(x.largest_shortfall))), (lab+"：谷の年", str(int(x.trough_year))),
                         (lab+"：回復年", r+"年" if r.isdigit() else r), (lab+"：2055年の差", pct(float(x.gap_2055)))]
            for m,lab in (("real_gdp","実質GDPの累計差（兆円）"),("consumption_volume","実質消費の累計差（兆円）"),("tax_total","税の累計差（兆円）"),("social_contributions","社会保険料の累計差（兆円）")):
                rows.append((lab, signed(float(c.loc[m].cumulative_2027_2055))))
            for m,lab in (("government_debt","政府総債務の差 2055年（兆円）"),("government_net_debt","政府純債務の差 2055年（兆円）"),("government_unpaid","政府の未払の差 2055年（兆円）"),("row_unpaid","ROW未払の差 2055年（兆円）"),("household_deposit","家計預金の差 2055年（兆円）")):
                rows.append((lab, signed(float(e.loc[m].gap_2055))))
            rows.append(("就業者の差（固定定義に経路なし）", signed(float(e.loc["employed_persons"].gap_2055), 0)))
            labels = [l for l,_ in rows]; values[p] = [v for _,v in rows]
        effects[sc][ref] = {"labels":labels, "values":values}

def stext(sc, p):
    r = strict[(strict.scenario==sc)&(strict.policy==p)].iloc[0]
    run = "30年完走" if r.result=="COMPLETED_30Y" else f"{int(r.stop_year)}年で停止"
    held = "抑制なし" if r.accepted_withholding_years=="なし" else f"抑制{r.accepted_withholding_years}年 {float(r.accepted_withholding_trn):.2f}兆円"
    return f"{run}／本線は{held}"
strict_rows = [[EV[s][0], *[stext(s,p) for p in POL]] for s in ("BG","TW","NK","CP")]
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

def span_or(v): return span(v)
constraints = {}
for sc in EV:
    k = ky[ky.scenario==sc].set_index("policy")
    labels = ["供給能力が制約した年数（29年中）","政府の未払がある年","金融部門の現金がマイナスの年","金融部門の現金の最小（兆円）","消費税率が予定より低い年（N3の審査）","反復回数の最大（上限1800）"]
    values = {p: [f"{int(k.loc[p].supply_bound_years)}年", span(k.loc[p].government_unpaid_years), span(k.loc[p].fin_cash_negative_years),
                  f"{float(k.loc[p].fin_cash_minimum):,.1f}", span(k.loc[p].n3_vat_below_plan_years) if p=="N3" else "—", str(int(k.loc[p].max_iterations))] for p in k.index}
    constraints[sc] = {"labels":labels, "values":values}
NOT = [["復旧の公費の民間負担分（半分）","未接続（支払い手が固定定義にない）"],["復旧の資材輸入・工事能力の転用・生産拠点の移転","未接続（旧経路の変数で、累積版の投資・輸入に入らない）"],
       ["死傷・避難による労働投入の減少","固定定義に係数がなく未接続（就業者は不変）"],["南海の直接税収損失10%","固定定義で別感度の扱いのため未実行"],
       ["石油ショック2026","今回の比較対象外"],["F：危機時の一時停止（50:50配分）","対象の措置が未接続のためSTOP"],["F：広基化の延期条件","条件が未定義でSTOP"],
       ["N3：著しい経済悪化・重大危機時の凍結・延期","閾値が未定義。既存の成長条件のみ（凍結判定は感度）"],["金融部門の資金不足への対応","規則がなく、現金のマイナスをそのまま表示"],
       ["経済停止（自然人口動態に対する成長の変化）・新しい危機","追加していない"]] + NOT
data = {"years":YEARS, "metrics":[{"key":k,"label":l,"unit":u,"kind":kd,"digits":dg} for k,l,u,kd,_,dg,_ in M], "scenarios":scenarios,
        "series":series, "rateYears":RY, "rates":rate_rows(), "activation":activation, "notConnected":NOT, "constraints":constraints,
        "effects":effects, "strict":strict_rows}
tpl = (Path(__file__).parent/"ui.template.html").read_text(encoding="utf-8")
html = tpl.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",",":"), allow_nan=False).replace("</","<\\/"))
(root/"UI").mkdir(exist_ok=True); (root/"UI/Comparison_M24ai_Standalone.html").write_text(html, encoding="utf-8")
print(len(html), len(series))
