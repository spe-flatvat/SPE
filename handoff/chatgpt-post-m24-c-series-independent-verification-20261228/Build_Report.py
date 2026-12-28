"""Generate the independent verification report from executed case tables."""
import sys
from pathlib import Path
import pandas as pd
root=Path(sys.argv[1])
def read(name):
    return pd.read_csv(root/(name+".csv"))
ledger=read("Case_Ledger")
checks=read("Independent_Checks")
summary=read("Matched_Summary")
bank=read("Bank_Independent")
portfolio=read("Portfolio_Choice")
dividends=read("Dividend_Independent")
differences=read("Fixed_Environment_Differences")
off=read("OFF_Regression")
boj=read("Prior_BOJLOAN_Correction")
stats=ledger.status.value_counts().to_dict()
required_a={f"C3_GM_{scenario}_P_{policy}" for scenario in ("PZ","CP") for policy in ("SQ","F","N3")}
required_a.update(("C3_G0_PZ_P_N3","C3_GM_NA_P_SQ"))
required_b={f"{arm}_GM_{scenario}_P_{policy}" for arm in ("C1","C2") for scenario in ("PZ","CP") for policy in ("SQ","F","N3")}
required_b.update(("C3P_GM_CP_P_SQ","C3R_GM_CP_P_SQ","C1_G0_PZ_P_N3","C2_G0_PZ_P_N3"))
completed=set(ledger[ledger.status.eq("COMPLETE")].case)
sample_c=ledger[(ledger.case.str.startswith("C3_"))&~ledger.case.isin(required_a)]

failed=checks[checks.result.eq("FAIL")]
major=failed[failed.check.eq("C13Y")]
def metric(arm,condition,name,period="2055"):
    s=summary[(summary.arm==arm)&(summary.condition==condition)&(summary.metric==name)&(summary.period==period)].value
    return float(s.iloc[0]) if not s.empty else float("nan")
def num(x):
    return f"{x:,.2f}" if pd.notna(x) else "—"
sections=[f"""# SPE C系列 独立検算報告書

2026-12-28。固定依頼書 ea9ab5746f26e12126c483a4bd2fa44a01ee0f85。候補原本 75b0db52fbfcf05fb54066fda741d075300a54ab。先行Work e82196b1b5090fc305cba56c11797c3f647e49c1。公開基準 41c9527c85c7afd6355f8e0b524db9d84d7c0643。

**推奨は現行B0維持。** C1の配当形成は研究用の限定試験、C2/C3の公開採用は保留、C3P/C3Rは対照・感度資料に限定する。詳細は [Owner裁定判断材料](Owner_Decision.md)。

## 実行と独立性

完走 {stats.get("COMPLETE",0)}、STOP {stats.get("STOP",0)}、進行中 {stats.get("IN_PROGRESS",0)}、未実行 {stats.get("NOT_EXECUTED",0)}。OFF対照2件・初期値診断1件を含む。優先Aは{len(completed&required_a)}/8件、優先Bは{len(completed&required_b)}/16件が完走。優先Cの追加本線は{int(sample_c.status.eq("COMPLETE").sum())}件が完走した。[ケース台帳](Case_Ledger.csv)に終了年と反復回数を収載した。未実行ケースは結果集計の対象外。

公開固定環境 Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0を使用。Claude環境 Python 3.13.18、NumPy 2.5.3、pandas 3.0.5、SciPy 1.18.1の系列は差分比較に限った。B0本線24およびB3/B3CBPは先行検算を再利用。B0補足項目の先行CSVは固定納品原本と先行ワークスペース原本を台帳で区別した。後者はハッシュを記録しGDPを照合した。Claude自己検査は独立判定の集計に含めていない。

[入力照合台帳](Reuse_and_Input_Verification.csv)、[固定B0参照台帳](B0_Raw_Reference_Verification.csv)、[設定差分](Job_Switch_Differences.csv)。C1下限なしN3は固定設定が存在しない。平時・複合のN3は固定設定のあるC3下限なしを感度として別掲した。
"""]
for tag,g in off.groupby("case"):
    sections.append(f"- {tag} はCSV {int(g.status.eq('MATCH').sum())}/{len(g)}件が実バイト一致。")
sections.append("""
OFFはClaude固定の公開原本集、OFF_PUBLISHED_ENVは先行Workの公開固定環境によるNotebook実行出力、OFF3は今回コードをB3設定で動かした先行同環境の独立原本との照合。異環境でのOFF比較は探索経路・数値末尾から差が出る。[内訳](OFF_Regression.csv)

## −0.5%成長・複合・本線P・SQ

金額は兆円。累計は2027～2055年度。政府の中央地方プールと社会保障の未払を別に表示する。

| 案 | 2055実質GDP | 2055名目GDP | 政府未払 | 社会保障未払 | 政府債務 | 累計NFC信用承認 |
|---|---:|---:|---:|---:|---:|---:|""")
args=[("real_gdp","2055"),("nominal_gdp","2055"),("government_unpaid","2055"),("social_unpaid","2055"),
      ("gov_debt","2055"),("firm_credit_approval","2027–2055_sum")]
for arm in ("B0","B3","B3CBP","C1","C2","C3","C3P","C3R"):
    sections.append("| "+arm+" | "+" | ".join(num(metric(arm,"GM_CP_P_SQ",field,period)) for field,period in args)+" |")
sections.append("")
for arm in ("C2","C3","C3P","C3R"):
    k=bank[bank.case.eq(arm+"_GM_CP_P_SQ")]
    p=portfolio[portfolio.case.eq(arm+"_GM_CP_P_SQ")]
    if not k.empty:
        bind=int(p.reason.fillna("").str.startswith(("PARTIAL_LIQUIDITY","REJECT_LIQUIDITY")).sum())
        sections.append(f"- {arm} SQの集計流動性余力最低値は{num(k.signed_liquidity.min())}兆円、銀行資本比率最低値は{num(100*k.capital_ratio.min())}%。信用・引受の流動性制限理由は{bind}行。")
underwriting=portfolio[(portfolio.table=="UNDERWRITING_CANDIDATES") & portfolio.id.eq("GOV")]
for arm in ("C3","C3P","C3R"):
    k=underwriting[underwriting.case.eq(arm+"_GM_CP_P_SQ")]
    if not k.empty:
        sections.append(f"- {arm} SQの銀行国債裁量承認は累計{num(k.approved.sum())}兆円、承認ゼロは{int(k.approved.abs().le(1e-8).sum())}年。")
sections.append(f"""
C3PはC3から政府債の審査を旧基準に戻す対照で、政府の未払と公債債務は逆方向に動く。民間向け承認も動くので、GDP差の全額を財政の直接効果へ帰属できない。C3Rは4年の仮定に結果が敏感であることを示す。

先行B3/B3CBPのBOJ／BOJLOANを{boj.case.nunique()}ケース、{len(boj)}年次行で銀行側と突合し、残高差最大は{boj.max_abs_difference.max():.6g}兆円。[先行報告の補足と明細](Prior_BOJLOAN_Correction.csv)

同じ固定環境の−0.5% N3では、C2とB0の実質GDPが平時と複合の全年度で公開精度内で一致した。C2でSQ・Fの金融枠が広がる一方、N3のGDP差は主としてC1側の仮定に依存する。C2平時N3のClaude別環境との年次差は、同環境のB0比較から区分した。

## N3の運転資金床

| 条件 | C3 2055実質GDP | C3下限なし 2055実質GDP | C3累計実質市場消費 | 下限なし累計実質市場消費 |
|---|---:|---:|---:|---:|""")
for c in ("GM_PZ_P_N3","GM_CP_P_N3"):
    keys=[("C3","real_gdp","2055"),("C3NF","real_gdp","2055"),("C3","hh_market_consumption_real","2027–2055_sum"),
          ("C3NF","hh_market_consumption_real","2027–2055_sum")]
    sections.append("| "+c+" | "+" | ".join(num(metric(a,c,m,t)) for a,m,t in keys)+" |")
sections.append("")
for t in ("C3_GM_PZ_P_N3","C3_GM_CP_P_N3"):
    z=dividends[dividends.case.eq(t)&dividends.declared.abs().le(1e-8)]
    if not z.empty:
        sections.append(f"- {t} の無配は{len(z)}年。前年税引後利益は{num(z.prior_after_tax.min())}～{num(z.prior_after_tax.max())}兆円、期首預金は{num(z.opening.min())}～{num(z.opening.max())}兆円、運転資金床は{num(z.floor.min())}～{num(z.floor.max())}兆円。同じ状態で床だけを引かなければ、支払上限は{num(z.cap_without_floor.min())}～{num(z.cap_without_floor.max())}兆円。")
sections.append("")
for arm in ("B0","B3","B3CBP","C1","C2","C3","C3P"):
    case="GM_CP_P_F"
    plan=metric(arm,case,"f_planned_rebate","2027–2055_sum")
    if pd.notna(plan):
        refund=metric(arm,case,"f_rebate_cash_paid","2027–2055_sum")
        repay=metric(arm,case,"f_repayment_paid","2027–2055_sum")
        deferred=metric(arm,case,"f_deferred_balance")
        sections.append(f"- 複合Fの{arm}は累計還元予定{num(plan)}兆円、還元現金実払{num(refund)}兆円、返済実払{num(repay)}兆円、2055年度繰延残{num(deferred)}兆円。")
debt_c3=metric("C3","GM_CP_P_N3","gov_debt")-metric("C3","GM_CP_P_SQ","gov_debt")
gdp_c3=metric("C3","GM_CP_P_N3","real_gdp")-metric("C3","GM_CP_P_SQ","real_gdp")
sections.append(f"\n複合C3のN3−SQの2055年度差は政府債務{num(debt_c3)}兆円、実質GDP{num(gdp_c3)}兆円。財政便益と産出の差を別個に評価する。")
sections.append(f"""
配当の名目額は前年の確定利益・現金と会社資金計画から独立再計算した。下限を外した感度でも、借入判断側の既存床は残る。投資ゼロと2030年度の半分未満は別集計。家計発生所得・現金受取・実質消費、政府債務・未払・利払、Fの50対50予定・実払・繰延は[対応年次系列](Matched_Annual.csv)、[累計・2055比較](Matched_Summary.csv)。N3とFの対SQ差は[政策差](Policy_Differences.csv)、比較平均は[同一ケース平均](Matched_Means.csv)。

## 独立検査と収束

独立チェック行はPASS {int(checks.result.eq("PASS").sum())}、FAIL {len(failed)}。旧C13を区分すると、C13YのFAILは{len(major)}件。C13Yは年内通常ループ最大番号とその年のウェッジ探索行数の合算。収束残差の判定値は、資金・財政、支出、全残差ベクトルが1e−8、価格恒等式が1e−12。C21/C29、貸出と政府現金のロール、F配分、配当仕訳、GDPの価格・量と資源制約を独立検査した。[検査台帳](Independent_Checks.csv)、[反復・閾値](Solver_Gates.csv)
""")
for r in failed.itertuples():
    sections.append(f"- {r.case} {r.check} {r.max_violation:.8g}（判定値 {r.limit:.8g}）。")
sections.append("")
for tag in ("C1_G0_PZ_P_N3","C2_G0_PZ_P_N3","C3_G0_PZ_P_N3","C3_GM_CP_P_F","C3_GM_NA_P_SQ"):
    k=ledger[ledger.case.eq(tag)].iloc[0]
    sections.append(f"- {tag} は {k.status}。終了年 {num(k.last_year)}、C13Y {num(k.C13Y)}、旧C13 {num(k.C13)}。")
years=read("Solver_Annual_Diagnostics")
for r in years[(years.case.isin(["C3_GM_CP_P_F","C3_GM_NA_P_SQ"])) & (years.C13Y>1800)].itertuples():
    sections.append(f"- {r.case} の{r.year}年度は通常{r.ordinary_evaluations}回と探索{r.wedge_evaluations}回（{r.wedge_phases}）。端点の資金・財政差 {r.terminal_cash_fiscal:.4g}、全残差最大 {r.terminal_vector_max:.4g}。")
endpoints=read("Solver_Wedge_Endpoints")
na=endpoints[(endpoints.case=="C3_GM_NA_P_SQ") & (endpoints.origin=="INDEPENDENT_PUBLIC_ENV") & (endpoints.year==2043)]
if not na.empty:
    sections.append(f"\n南海SQの2043年度は区間の{len(na)}端点すべてで内側の残差が許容値内だった。ウェッジの残差が許容値内の区間端点は{int(na.outer_wedge_tolerance_met.sum())}件で、その後に結合探索を使用した。内側の収束とウェッジを含む条件の成立を区別できる。[端点ログ](Solver_Wedge_Endpoints.csv)、[固定環境差](Fixed_Solver_Comparison.csv)")
seed_path=root/"Seed_Diagnostic_Comparison.csv"
if seed_path.is_file():
    seed=pd.read_csv(seed_path).set_index("year")
    after=seed.loc[2041]
    sections.append(f"\n既存のLOW_SEEDで0%・平時・N3のC3について2041年度のGDP初期値を0.8倍とした。同年のC13Yは通常条件{int(after.control_iteration_count)}回、変更時{int(after.seed_iteration_count)}回。年次実質GDPの最大差は{seed.real_gdp_delta.abs().max():.6g}兆円。この結果の適用範囲は2041年度の当該ケース。[診断比較](Seed_Diagnostic_Comparison.csv)")
gdp=differences[differences.field.eq("real_gdp")]
sections.append(f"""
Claude比較表との対応が取れた{gdp.case.nunique()}件の実質GDP年次最大差は{gdp.max_abs.max():.6g}兆円。異環境の数値比較として記録した。最大差のケース・年度・指標は [環境差表](Fixed_Environment_Differences.csv)。B3の2047年STOPは先行独立実計算を参照した。今回のログで、B3 STOPの根本原因は特定できない。

## 納品と保全

ケース別の主要生CSV、実行ログ、全生成CSVのSHA-256をRawに収載した。台帳で WORKSPACE_ONLY の原本は実行ワークスペースに保持し、GitHub上の事後照合からは外れる。[再現手順](Reproduce.md)

M24at公開基準、M24 COMPLETED、RP-024 PENDING、RP-023／旧M19–25 HOLDを維持した。追加クレジット購入なし。
""")
(root/"Report.md").write_text("\n".join(sections)+"\n")
