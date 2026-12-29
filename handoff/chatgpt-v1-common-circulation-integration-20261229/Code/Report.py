"""Render the evaluated research findings once existing run files have been assembled."""
import sys
from pathlib import Path

import pandas as pd

a = Path(sys.argv[1])
data = pd.read_csv(a / "Annual.csv").set_index(["case", "year"])
checks = pd.read_csv(a / "Checks.csv").set_index("case")
expected = {f"{arm}_{p}" for arm in ("FIX","ROW","BANK","JOIN","JOIN50") for p in ("SQ","F","N3")}
observed = expected.intersection(checks.index)
completed = {name for name in observed if checks.loc[name,"last_year"] == (2075 if name.startswith("JOIN50") else 2055)}
print("""# SPE 共通経済・金融循環の統合実計算

正式V1固定 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1。重点条件は非労働成長−0.5%、複合リスク、追加対外需要50%、R100。金額は兆円。研究用コピーを用いた。

## 実装
対外側は、前年に受理された家計の資産需要と既存基礎注文を、期首現金余力で制限して注文を形成する。家計の追加注文は既存の50%仮定を残す。他主体の注文を一律に削る共通GDP枠を外し、注文額、現金、円建て契約と対象輸出債権の制約を使った。実行時に家計・企業・金融法人の円預金を引き落とし、ROWの円建て負債と居住者資産を同額計上する。適格な古い輸出債権の相手先への決済を通じて企業への現金を記帳し、NFC自己購入分を企業現金純受取から除く。直接投資再投資は現金受取と分ける。一般の外国証券購入を輸出決済と同一視する仕様ではない。

銀行側は、前年確定の配当前利益、資本余力、準備・自行現金と既存配当債務から新規宣言余力を計算する。前年資本は引当反映済み。既存未払の先払いと受取側同時減額を既存決済へ接続した。口座の資本・現金余力が回復すれば新規宣言は可能。借換えは既存VIABLEにより返済可能性と債務上限を満たす場合だけ認め、元本・引当を免除しない。信用上限や資本比率を引き下げていない。研究オーバーレイの償還支払変数初期化はFIXで対照した。

[Constraints.md](Constraints.md) に上限の根拠と未識別事項。[Source_Identity.md](Source_Identity.md) にClaude固定入力と集計の実バイト照合。
""")
print(f"## 実行状態\n\n重点15件中、指定最終年までの出力を確認したのは {len(completed)} 件。")
missing = sorted(expected - completed)
if missing:
    print("未完走または未確認の系列は " + "、".join(missing) + "。")
print("""30年の比較はFIX（償還修正だけ）、ROW（対外単独）、BANK（配当・借換え）、JOIN（統合）。JOIN50は独立に2075年まで実行。ClaudeのCAとL50は固定集計を表示し、当方再実行および生CSV照合件数に含めない。重点外の正式条件は今回の比較用研究構成では未計算。

## 2055年の施策別比較

| 系列 | 実質GDP | 企業投資 | 信用承認 | 輸出未収 | 企業延滞 | 銀行資本 | 未払配当 | 政府未払 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|""")
def fmt(x):
    return f"{x:,.2f}" if pd.notna(x) else "—"
cols=["real_gdp","real_firm_formation","nfc_credit_approval","export_claim_close","nfc_loan_arrears","bank_equity","bank_div_payable","government_unpaid"]
for policy in ("SQ","F","N3"):
    for arm in ("V1","FIX","Claude_CA","ROW","BANK","JOIN"):
        ix=(arm+"_"+policy,2055)
        if ix in data.index:
            print("| "+" | ".join([ix[0], *(fmt(data.at[ix,col]) for col in cols)])+" |")
print("""\n## 50年の結果

| 系列 | 年 | 実質GDP | 企業投資 | 信用承認 | 銀行資本 | 輸出未収 | 借入需要がある最初の承認ゼロ | その後の承認再開 |
|---|---:|---:|---:|---:|---:|---:|---:|---|""")
for policy in ("SQ","F","N3"):
    for arm in ("Claude_L50","JOIN50"):
        key=f"{arm}_{policy}"
        if key not in data.index.get_level_values(0):
            continue
        part=data.loc[key]
        zero=part.index[(part.nfc_credit_demand>1e-8)&(part.nfc_credit_approval<=1e-8)]
        resume=[str(y) for y in part.index if y-1 in zero and part.at[y,"nfc_credit_approval"]>1e-8]
        for year in (2065,2075):
            if year in part.index:
                print("| "+" | ".join([key,str(year),*(fmt(part.at[year,c]) for c in ["real_gdp","real_firm_formation","nfc_credit_approval","bank_equity","export_claim_close"]),str(zero[0]) if len(zero) else "なし","、".join(resume) or "なし"])+" |")
print("""\n## 切り分け

以下は2027〜2055年の累計。単独案はFIXとの差で読む。両者の効果を加算して統合の値を推定できない。

| 系列 | 実質GDP累計 | 実質市場消費累計 | 家計可処分所得累計 | 対外資産取得累計 | 既往輸出回収累計 | 実払配当累計 | 借換元本累計 |
|---|---:|---:|---:|---:|---:|---:|---:|""")
for policy in ("SQ","F","N3"):
    for arm in ("FIX","ROW","BANK","JOIN"):
        key=f"{arm}_{policy}"
        if key in completed:
            t=data.loc[key].loc[2027:2055]
            cs = ["real_gdp","real_market_hh_consumption","household_income","foreign_assets_bought","export_old_cash_recovery","bank_div_paid","nfc_refinanced"]
            print("| "+" | ".join([key,*(fmt(t[c].sum(min_count=1)) for c in cs)])+" |")
print("\n## 検証\n")
if completed:
    local=checks.loc[sorted(completed)]
    print(f"受理残差最大 {local.accepted_residual_max.max():.3e}、年内評価最大 {int(local.c13y_max.max())}。企業貸出実行と帳簿の差最大 {local.drawn_credit_book_gap_max.max():.3e}。")
    print(f"輸出債権ロール最大 {local.export_claim_roll_gap_max.max():.3e}、ROW債保有者と発行の差最大 {local.foreign_holder_issue_gap_max.max():.3e}、輸出決済現金差最大 {local.row_settlement_cash_gap_max.max():.3e}。")
    print(f"銀行資本ロール最大 {local.bank_equity_roll_gap_max.max():.3e}、配当債務ロール最大 {local.dividend_roll_gap_max.max():.3e}。")
    for policy in ("SQ","F","N3"):
        x,y=f"FIX_{policy}",f"V1_{policy}"
        if x in completed:
            d=data.loc[x,cols]-data.loc[y,cols]
            print(f"- {policy}の償還状態修正のみの主要年次系列最大差は {d.abs().max().max():.3g}。他指標は差分表に収載。")
        x,y=f"JOIN50_{policy}",f"JOIN_{policy}"
        if x in completed and y in completed:
            d=data.loc[x,cols].loc[:2055]-data.loc[y,cols]
            print(f"- {policy}の30年・50年統合による2055年までの主要系列最大差は {d.abs().max().max():.3g}。")
print("""
2055年後は人口・価格・輸出等の延長規則に依存する境界感度。銀行破綻処理・増資、外貨建て・為替価格形成、非居住者の対内投資需要の新規行動則、NISAの独立較正、機関の投資目標の再較正は未実装。既存の対外勘定・非居住者資産取引は保持。現金・金融資産取引・再投資を区分して比較するが、外貨建てを含む完全な国際収支閉合を立証していない。追加の合同署名や正式政策変更は行わない。

年次表と照合は Annual.csv、Annual_Differences.csv、Checks.csv。図は [Comparison.html](Comparison.html)。生原本は Raw_Manifest.csv で照合し、個別索引から回収。GitHub納品と事後照合は成果固定・報告後の別工程。
""")
