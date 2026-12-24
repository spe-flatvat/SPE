"""Build v1 candidate data and the Owner decision table from annual aggregates."""
import csv, json, math, sys
from pathlib import Path

work, upstream, out = map(Path, sys.argv[1:])
def read(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))
def number(value):
    try:
        v=float(value)
        return v if math.isfinite(v) else None
    except (TypeError,ValueError):
        return None

metrics={
 "gdp_real":("実質GDP","兆円・モデル2026年価格"),
 "gdp_nominal":("名目GDP","兆円・当年価格"),
 "hh_disposable_accrual":("家計可処分所得（発生）","兆円・当年"),
 "hh_cash_income_Yd":("家計現金所得（Yd）","兆円・当年"),
 "hh_consumption":("家計消費","兆円・当年"),
 "nfc_capex":("企業設備投資","兆円・当年"),
 "nfc_deposit":("企業預金","兆円・期末"),
 "nfc_credit_demand":("企業借入需要","兆円・当年"),
 "nfc_credit_approved":("企業借入承認","兆円・当年"),
 "bank_liquidity_cap":("銀行の流動性による信用上限","兆円・当年"),
 "tax_rate_standard":("消費税の標準税率","％"),
 "tax_rate_food":("食料品の消費税率","％"),
 "nominal_tax":("モデル税収","兆円・当年価格"),
 "gov_debt_gg":("一般政府債務","兆円・期末"),
 "gov_unfunded_central_local":("中央・地方の資金未調達","兆円・年間不足額"),
 "gov_payable_close":("政府の取引未払","兆円・期末"),
 "row_debtor_close":("ROW債務・未払台帳","兆円・期末"),
 "export_order":("輸出の発生注文","兆円・当年"),
 "export_new_unpaid":("輸出の新規未払","兆円・当年"),
 "export_recovery":("輸出旧債権の回収","兆円・当年"),
 "row_payment":("ROW現金決済","兆円・当年"),
}
original=read(upstream/"Data/Annual_Comparison.csv")
local=read(work)
cases=[]
labels={"IQ0":"SQ・基準","IF0":"F・政策比較","IN0":"N3・共通個人税",
        "FLN":"F・CLR按分","DF":"F・CLR按分と引受免除",
        "FL":"F・LAWのみ","FLW":"F・引受免除のみ",
        "SQN":"SQ・CLR按分","N3N":"N3・CLR按分",
        "SQW":"SQ・引受免除","N3W":"N3・引受免除",
        "DSQ":"SQ・両診断","DN3":"N3・両診断"}
main={"IQ0","IF0","IN0"}
model_commit="c64723b3e3292865cafb41636e4f48ad60c0d6de"
for tag,label in labels.items():
    rows=[r for r in local if r["case"]==tag]
    independent=bool(rows)
    if not rows and tag not in main:
        rows=[r for r in original if r["case"]==tag]
    if not rows:
        continue
    annual=[]
    for r in rows:
        row={"year":int(r["year"])}
        for key in metrics:
            v=number(r.get(key))
            row[key]=v*100 if v is not None and key.startswith("tax_rate_") else v
        annual.append(row)
    last=annual[-1]["year"]
    cases.append(dict(id=tag,label=label,diagnostic=tag not in main,policy=rows[0]["policy"],
        scenario="ROW債なし",last=last,stop=None if last==2055 else last+1,
        status="確定年次" if independent else "Claude固定集計・独立照合未了",
        assumption="追加候補OFF" if tag in main else f"{rows[0]['profile']}・未採用",
        model="固定Work環境の独立実行" if independent else "Claude補完環境の固定集計",
        commit=model_commit,date="2026-12-25",annual=annual))
settings=dict(schema=1,date="2026-12-25",model="M22累積統合",commit=model_commit,cases=cases,
              metrics={k:dict(label=v[0],unit=v[1]) for k,v in metrics.items()})
(out/"UI_Data.json").write_text(json.dumps(settings,ensure_ascii=False,allow_nan=False),encoding="utf-8")

by={(r["case"],int(r["year"])):r for r in original}
decision=[]
for r in read(upstream/"Config/Pairs.csv"):
    tag,base=r["candidate_case"],r["baseline_case"]
    actual={r["case"] for r in local}
    def diff(y,key):
        before=number(by.get((base,y),{}).get(key))
        after=number(by.get((tag,y),{}).get(key))
        return None if before is None or after is None else after-before
    decision.append(dict(case=tag,reference=base,profile=r["candidate_profile"],status=r["status"],
                         note=r["note"],data_scope="Claude固定集計を再計算した差分",
                         independent_case_available=tag in actual,
                         nominal_GDP_2042_delta=diff(2042,"gdp_nominal"),
                         nominal_GDP_2055_delta=diff(2055,"gdp_nominal"),
                         ROW_debt_2055_delta=diff(2055,"row_debtor_close")))
with (out/"Owner_Candidates.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(decision[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(decision)

# Measure interaction within the same LAW stratum. Independently executed F
# alone and the pair are separately compared in the Work verification table.
fields=["policy","year","law_gdp","clr_gdp","waiver_gdp","joint_gdp","additive_gdp","interaction",
        "first_low_deposit_law","first_low_deposit_joint","joint_row_debt_2055","scope"]
def first(tag):
    return next((int(r["year"]) for r in original if r["case"]==tag and int(r["year"])>=2030
                 and (v:=number(r["nfc_deposit"])) is not None and v<1.),None)
with (out/"Diagnostic_Interaction.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.writer(f,lineterminator="\n");w.writerow(fields)
    for pol,base,clr,waiver,joint in (("SQ","SQL","SQN","SQW","DSQ"),
                                     ("F","FL","FLN","FLW","DF"),
                                     ("N3","N3L","N3N","N3W","DN3")):
        for y in (2038,2042,2055):
            b,c,wv,j=(number(by[(tag,y)]["gdp_nominal"]) for tag in (base,clr,waiver,joint))
            additive=c+wv-b
            w.writerow([pol,y,b,c,wv,j,additive,j-additive,first(base),first(joint),
                        number(by[(joint,2055)]["row_debtor_close"]),"CLAUDE_FIXED_AGGREGATES"])
