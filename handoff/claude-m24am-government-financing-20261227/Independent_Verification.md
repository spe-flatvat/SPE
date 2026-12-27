# 独立検算の入口（別工程）

今回の自己検査は独立検算ではない。検算者は `Code/analyze_am.py`・`Code/checks_am.py` を使わず、下の項目を自分のコードで作り直す。Pyodide別管制の作業は含まない。

## 固定入力

- 依頼書：`51bc026061ee4e1269332e97d01df7ef3641557e` `handoff/claude-m24am-government-financing-request-20261227/Request.md`
- Owner裁定：`1fc3657c65f02a860edc0bb2676630945800b13a`
- 比較元：`affe487281ca1820f000072ee52572407fd1b3e1`（M24ak）
- 本納品：このファイルを含むコミットの本フォルダ。`SHA256SUMS.txt` で照合する。
- コード差分：`Code/Diff.patch`（M24ak納品の `Runtime/bank_cb` に対する差分）

## 確認項目

1. 差分：`NativeRebate.py` の追加がすべて `SPE_F_ALLOC=DEFER` の内側にあること。`AgentYear.py` の償還記帳の統一が、M24ak経路の数値を変えないこと。M24q経路に加えた現金・満期・銀行保有の上限の当否。
2. 回帰：`G0_{PZ,NA,CP}_CUR_{SQ,F,N3}` の9本がM24akの `Raw_Run_Hashes.csv` と一致すること。
3. 実払試験：`Config/Jobs_Positive_Repayment*.txt` を旧・新コードで実行し、政府預金・国債残高・保有者別の現金を台帳から作り直すこと。
4. 原因分解：`ledger.csv`・`repayments.csv`・`Native_Government_Cash.csv` から政府未払の増減を作り直すこと（残差1e-6以内）。
5. 発行条件：枠の値を原典（FY2019・FY2021決算、FY2026当初）と照合すること。借換が枠外であること。
6. 引受：上限なしの条件で、承認・決済が銀行の流動性・自己資本の余力内であること（`Underwriting_Candidates.csv`）。日銀引受0。
7. F繰延：原資年別に 予定＝実行＋未実行。停止年の実行0。全ケースの実行0の理由（余剰現金0）。
8. −0.5%の負の預金・企業の資金不足の記録の位置と規模、現行条件との比較。
9. 報告の表：`Data/`・`Ledger/` からの再集計。
