"""Build outcome tables and limitations from the run manifest."""
from pathlib import Path
import sys

import pandas as pd

root = Path(sys.argv[1])
summary = pd.read_csv(root / "Summary.csv")
checks = pd.read_csv(root / "Checks.csv").set_index("case")
jobs = dict((line.split()[0], int(next(x[4:] for x in line.split() if x.startswith("END="))))
            for filename in ("Jobs.txt", "Guard.txt")
            for line in (root / "Config" / filename).read_text().splitlines() if line.strip())
ran = {}
for f in sorted((root / "Logs").glob("*.log")):
    for line in f.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] in jobs and parts[1].startswith("exit="):
            ran[parts[0]] = int(parts[1].removeprefix("exit="))
count = sum(int(checks.at[case, "last_year"]) == end for case, end in jobs.items() if case in checks.index)
print("""# SPE 政府資金調達・国際金融循環・信用回復の限定研究

固定依頼書 16ad91b4f27623b3fb73b76f2e34227960cf9d55。非労働成長−0.5%、複合リスク、対日支払50%、R100。金額は兆円。正式V1、先行Work、Claude本体と、新候補を比較する。

## 接続と境界

- 政府は既存の資金調達と発行枠、支払順位を用いる。受理済み期首政府未払を名目GDPで割ったリスク指標と利回り提示が、既存の資金制約付き家計・企業注文を調整する。注文の棄却・未調達・政府から企業への現金履行が従来の国債市場と相手部門台帳へ接続される。銀行は既存の資本・流動性審査で引き受ける。利回り提示は需要感度であり、契約クーポンや国債価格の内生化ではない。
- ROWの外貨建て請求は、銀行の受理済み資本・流動性による円換金枠と、ROWが別に持つ有限外貨支払枠の両方に制約される。成立時だけ請求を減額し、円預金と金融機関の外貨建て資産を計上する。外貨枠は検証用期首ストックで、決済につれ減少する。固定為替、外貨補充ゼロ。Claudeの無制約外貨は対照のみ。
- 銀行は先行Workの利益・配当制約と条件付き借換え、Claudeの期限超過債権償却と企業配当平滑化を再利用した。受理済み貸出審査の需要、承認、理由を毎年追跡した。償却直前の銀行資本・延滞残高と、償却後の残高を別列で示す。SAFEではH3の家計国債注文にもリスク係数を適用し、実際に自己資本から落とす額を資本保全バッファー超過額以下に制限する。JOINは旧償却上限を使用した接続対照。
- 非居住者の円建て国債新規注文、外貨資産の運用・満期・為替価格形成、資金制約付き銀行増資、企業退出・能力毀損は未実装。有限外貨枠は外貨勘定全体の閉合を実証するものではない。市場拡張と信用回復機構の完成は未達。

## 実行
""")
print(f"試験{len(jobs)}条件中、終了コード確認 {len(ran)}件、目的年まで受理 {count}件。未完走・未確認を下表で区別する。")
print("\n| ケース | 目的年 | 受理最終年 | 終了コード | 年内評価最大 |\n|---|---:|---:|---:|---:|")
for case, end in jobs.items():
    last = int(checks.at[case, "last_year"]) if case in checks.index else "—"
    evaluations = int(checks.at[case, "c13y_max"]) if case in checks.index else "—"
    print(f"| {case} | {end} | {last} | {ran.get(case, '—')} | {evaluations} |")
print("\n## 長期比較\n")
print("| 系列 | 年 | 実質GDP | 企業実質投資 | 政府未払 | 輸出未収 | 初回信用停止 | 停止年数 | 再開 |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---|")
for _, r in summary.iterrows():
    if r.year != 2075 or not r["case"].startswith(("OLD_EXT_", "WORK_", "CLAUDE_", "GFCR_JOIN75_", "GFCR_SAFE75_", "GFCR_FX300_", "GFCR_FX1200_")):
        continue
    stop = int(r.first_stop) if pd.notna(r.first_stop) else "なし"
    resume = str(r.resumes) if pd.notna(r.resumes) else "なし"
    print(f"| {r['case']} | {r.year} | {r.real_gdp:,.2f} | {r.real_firm_formation:,.2f} | {r.government_unpaid:,.2f} | {r.export_claim_close:,.2f} | {stop} | {r.stop_years} | {resume} |")
print("""
Checks.csv はGDP構成・銀行資本・準備・中銀貸付・輸出債権・政府資金調達・相手勘定・外貨支払枠の残差を記録する。Compatibility.csv は全OFF比較、Claude再計算、30年／50年共通期間と記憶5／15の差を示す。受理残差と年内評価回数は別判定。Causal_Trace.md は停止・枯渇前後の企業・政府・ROWの受理値を示す。自己検算である。

先行Workの固定納品とClaudeの固定コード・原本は Input_Verification.csv でサイズとSHA-256を検証した。新規実行の生原本の索引は Raw_Manifest.csv。実際に固定版から取得できる範囲は Custody_Scope.md を参照。

正式Version 1.0、政策本文、mainに変更なし。RP-023／旧M19–25 HOLD、RP-024 PENDING。
""")
