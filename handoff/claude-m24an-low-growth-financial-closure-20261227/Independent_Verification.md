# 独立検算の入口（別工程）

今回の自己検査は独立検算ではない。検算者は `Code/analyze_an.py`・`Code/checks_an.py`・`Code/trace_an.py` を使わず、下の項目を自分のコードで作り直す。Pyodide別管制の作業は含まない。

## 固定入力

- 依頼書：`41ebaa628bfcd4ce475a472bcb2f0238cc49e5b2` `handoff/claude-m24an-low-growth-financial-closure-request-20261227/Request.md`
- 比較元：`5835b1bbb7d68c08bd922d19916675d1499566df`（M24am）
- Owner裁定レシート：`1fc3657c65f02a860edc0bb2676630945800b13a`
- 本納品：このファイルを含むコミットの本フォルダ。`SHA256SUMS.txt` で照合する。
- コード差分：`Code/Diff.patch`（M24am納品の `Runtime/bank_cb` に対する差分）

## 確認項目

1. 差分：追加がすべて `SPE_FIN_CASH`・`SPE_NFC_PRINCIPAL` の内側にあること。`Intraperiod.py` の返済原資の再構成に同じ上限を入れた当否。
2. 回帰：スイッチOFFのケースがM24amの `Raw_Run_Hashes.csv` と一致すること。
3. 原因：`Ledger/Cause_Trace_*.csv` の初年の取引を `ledger.csv`・`repayments.csv`・`accounting_journal.csv`・`negative_funding.csv` から作り直すこと。
4. 資金保存：部門別の預金の増減＝当年の収支＋旧債権の回収＋資金調達。ROW以外の未払残高の増減＝当年の未払−回収。
5. V1：金融部門の年末預金が負にならないこと。未払が消されずに残り、回収が既存の順で行われること。
6. V2：元本返済が清算前の手元資金を超えないこと。超過分が銀行の延滞債権に残ること。
7. 報告の表：`Data/` からの再集計。
