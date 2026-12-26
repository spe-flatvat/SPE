"""Build UI/Comparison_M24v_Standalone.html.  build_ui.py REPO   (from the delivery root).  Python -I -B.
All numbers come from Data/*_M24v.csv and from the fixed cumulative CSVs of earlier deliveries.  Missing = null."""
import json, sys
import pandas as pd
REPO = sys.argv[1]; Y = list(range(2027, 2056))
METRICS = [  # key, label, group, kind
    ("real_gdp", "実質GDP", "経済", "flow"), ("nominal_gdp", "名目GDP", "経済", "flow"),
    ("household_consumption", "家計消費（窓口負担を含む）", "経済", "flow"), ("household_disposable_income", "家計の可処分所得", "経済", "flow"),
    ("consumption_unmet", "未充足の消費", "経済", "flow"), ("business_investment", "企業の設備投資", "経済", "flow"), ("exports", "輸出", "経済", "flow"),
    ("tax_all_to_government", "税収（所得・法人・消費・生産税の受取）", "税", "flow"), ("income_tax", "所得税", "税", "flow"),
    ("corporate_tax", "法人税", "税", "flow"), ("consumption_tax", "消費税（輸入分を含む）", "税", "flow"),
    ("premium_household", "保険料・家計（発生）", "社会保険", "flow"), ("premium_employer", "保険料・事業主（発生）", "社会保険", "flow"),
    ("employer_change_borne_by_firms", "事業主分のうち企業が負担した増減", "社会保険", "flow"),
    ("patient_charge", "窓口負担", "社会保険", "flow"), ("benefit_total", "社会保険給付", "社会保険", "flow"),
    ("benefit_pension", "うち年金の現金給付", "社会保険", "flow"), ("benefit_medical_care", "うち医療・介護", "社会保険", "flow"),
    ("public_funding", "公費（政府→社会保険）", "社会保険", "flow"), ("revision_pension", "年金の上乗せ保険料", "社会保険", "flow"),
    ("fund_deposits", "基金の預金（資産）", "基金", "stock"), ("pension_bond_pool", "年金の国内債（売却可能な残り）", "基金", "stock"),
    ("pension_bond_sale", "年金の国内債売却", "基金", "flow"), ("fund_unpaid", "基金の未払", "基金", "stock"),
    ("pension_unpaid", "うち年金の未払", "基金", "stock"), ("med_ltc_unpaid", "うち医療・介護の未払", "基金", "stock"),
    ("government_debt", "政府債務（国・地方）", "政府", "stock"), ("government_unpaid", "政府の未払", "政府", "stock"),
    ("nfc_wage_unpaid", "企業の賃金の未払（当年分）", "企業の資金", "flow"), ("nfc_deposit", "企業の預金", "企業の資金", "stock"),
    ("row_recovery_to_nfc", "企業が回収した過年度の輸出代金", "海外決済", "flow"), ("row_old_claims_paid_total", "海外の旧債権支払（全体）", "海外決済", "flow"),
    ("row_export_claims_close", "輸出の未回収残高", "海外決済", "stock"),
]


def arrays(t):
    t = t.copy()
    t["revision_pension"] = t["revision_PEN"].fillna(0.0)   # no pension revision in that case = nothing added
    t = t.set_index("year").reindex(Y)
    return {k: [None if pd.isna(v) else round(float(v), 4) for v in t[k]] for k, *_ in METRICS if k in t}


H = pd.read_csv("Data/Annual_Comparison_M24v.csv")
cases = {c: arrays(x) for c, x in H.groupby("case")}
ctl = pd.read_csv("Data/Control_M24u_Annual_M24v.csv")
cases["URPQ_M24u"] = arrays(ctl[ctl.case == "URPQ"])

STAGE_METRICS = [["real", "実質GDP 累計2027–55"], ["cons", "家計消費 累計"], ["disp", "可処分所得 累計"], ["gov", "政府の未払 2055残高"],
                 ["fund", "社会保険の未払 2055残高"], ["debt", "国・地方債務 2055残高"]]
COLS = dict(real=("real_gdp_sum_2027_2055",), cons=("household_consumption_sum_2027_2055",), disp=("household_disposable_income_sum_2027_2055",),
            gov=("gov_general_payables_close_2055", "government_payables_close_2055"), fund=("social_funds_payables_close_2055",),
            debt=("central_local_debt_close_2055",))


def stage(sid, label, folder, file, tags, commit, table=None):
    t = table if table is not None else pd.read_csv(f"{REPO}/handoff/{folder}/Data/{file}")
    values = {}
    for pol, tag in zip(("SQ", "F", "N3"), tags):
        row = t[t.case == tag]
        assert len(row) == 1, (sid, tag, len(row))
        values[pol] = {}
        for k, names in COLS.items():
            col = next((n for n in names if n in t.columns), None)
            v = None if col is None or pd.isna(row[col].iloc[0]) else round(float(row[col].iloc[0]), 3)
            values[pol][k] = v
    return dict(id=sid, label=label, values=values, tags=list(tags), commit=commit)


C24v = pd.read_csv("Data/Comparison_Cumulative_M24v.csv").rename(columns={
    "real_gdp_sum": "real_gdp_sum_2027_2055", "household_consumption_sum": "household_consumption_sum_2027_2055",
    "household_disposable_income_sum": "household_disposable_income_sum_2027_2055", "government_unpaid_2055": "gov_general_payables_close_2055",
    "fund_unpaid_2055": "social_funds_payables_close_2055", "government_debt_2055": "central_local_debt_close_2055"})
S = [
    stage("M24p", "社会保険の追加接続前（発行枠 名目GDP×6.57%）", "claude-m24s-social-insurance-baseline-20261226", "Comparison_Cumulative_M24s.csv", ("PBXQ", "PBXF", "PBXN"), "828e5a85996a1fe9427373caddb3520eea47a8ce"),
    stage("M24q", "年金の国内債売却を接続", "claude-m24q-debt-redemption-pension-assets-20261226", "Comparison_Cumulative_M24q.csv", ("HPDQ", "HPDF", "HPDN"), "11297a65f5c3542f5f8de31e2424cbdb4f678a8a"),
    stage("M24r", "給付・公費の連動と保険料改定（統合診断）", "claude-m24r-social-insurance-finance-20261226", "Comparison_Cumulative_M24r.csv", ("SINQ", "SINF", "SINN"), "30dae1e321a708deab77549b684b14c94cdf1dac"),
    stage("M24s", "基準年と制度別収支の整合", "claude-m24s-social-insurance-baseline-20261226", "Comparison_Cumulative_M24s.csv", ("SIQ", "SIF", "SIN"), "eac82f49e277c1cd5bf3c25cd54ac6b24ef619f4"),
    stage("M24t", "施策固有制度を接続（固定保険料）", "claude-m24t-social-insurance-policy-native-20261226", "Comparison_Cumulative_M24t.csv", ("TSQ", "TSF", "TSN"), "a5cb11e32042c2e472afef206192b031d4542186"),
    stage("M24u", "全額保険料改定＋F/N3固有の負担・給付（現行の回収順）", "claude-m24u-social-insurance-burden-relief-20261226", "Comparison_Cumulative_M24u.csv", ("URPQ", "WRPF", "WRPN"), "0c95667ec8e465c41fffe7af216dceefc18daa6d"),
    stage("M24v-a", "M24u＋回収順を按分（13.8兆は区分のみ、年金改定なし）", None, None, ("AQR0", "AFR0", "ANR0"), "本納品", C24v),
    stage("M24v-b", "同上、13.8兆に医療・介護の伸びを適用", None, None, ("AQG0", "AFG0", "ANG0"), "本納品", C24v),
    stage("M24v-c", "M24v-a＋年金改定（未払が出た分）", None, None, ("AQRC", "AFRC", "ANRC"), "本納品", C24v),
    stage("M24v-d", "M24v-a＋年金改定（毎年の不足分）", None, None, ("AQRA", "AFRA", "ANRA"), "本納品", C24v),
]
BASE = "https://github.com/spe-flatvat/SPE/tree/"
SOURCES = ["依頼書固定Commit b40e84b4a011a659519dc977cc497e767de12ad9（M24v）／基準固定納品 M24u 0c95667ec8e465c41fffe7af216dceefc18daa6d",
           "表示値は本納品の Data/Annual_Comparison_M24v.csv と Data/Control_M24u_Annual_M24v.csv から生成。単位は兆円・名目（実質GDPは固定価格）。期間2027–2055年（2026年は起点）。",
           "共通の前提：国債発行枠 名目GDP×6.57%（作業仮定）、輸出数量は固定経路、年金の国内債売却は診断仮定、マクロスライド基礎年金2052年度まで。"] + [
           f"{s['id']}: {s['label']} — ケース {', '.join(s['tags'])} — 固定Commit {s['commit']}" for s in S]
STOPS = ["正式採用・Acceptance・公開承認はしていません。全ての追加スイッチは既定OFFです。",
         "限定STOP：国民経済計算の付表9（全国・2024年度）の制度別数値は取得できず、13.8兆円の識別は橋渡し式と府県表の構造で裏付けています。",
         "限定STOP：年金の海外資産・株式・区分不明資産は売却していません。",
         "年金の保険料率は現行法では固定です。上乗せは不足の大きさを測る診断です。",
         "2040年以降は企業の預金が尽き、賃金の未払が発生します（指標「企業の賃金の未払」）。2040〜42年の消費の落ち込み（N3で最大）は主にこれによります。M24l・M24mで確認した構造で、本作業では直していません。",
         "F・N3の窓口割合は平均の実効割合を動かす簡略診断で、受診行動は変えていません。",
         "実機スマホでの操作、画面読み上げ、古いブラウザでの表示は未検査です。",
         "RP-023／旧M19–25 HOLD、RP-024 PENDING は維持。"]
data = dict(years=Y, metrics=[dict(key=k, label=l, group=g, kind=t) for k, l, g, t in METRICS], cases=cases, stages=S,
            stage_metrics=STAGE_METRICS, sources=SOURCES, stops=STOPS)
tpl = open("Code/ui.template.html", encoding="utf-8").read()
assert tpl.count("/*DATA*/") == 1
html = tpl.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/"))
open("UI/Comparison_M24v_Standalone.html", "w", encoding="utf-8").write(html)
print(len(html), "bytes;", len(cases), "cases;", len(S), "stages")
