# 独立検算の入口（2026-12-27 09:00 JST以降の別工程）

今回の自己検査は独立検算ではない。検算者は `Code/analyze_aj.py` を使わず、下の項目を自分のコードで作り直す。

## 固定入力

- 依頼書：`21f652fd358725ab6f052de5fc7816a642b92eae` `handoff/claude-m24aj-crisis-finance-recovery-request-20261227/Request.md`
- 本納品：このファイルを含むコミットの本フォルダ。`SHA256SUMS.txt` で実バイトを照合する。
- 比較元：`3db46d090239bbe21570d348d122f9e35c93f789`（M24ai）、`f8d70da24032f5c565768a0d0bff0d4288d189ca`（M24ah）。
- コード差分：`Code/Diff.patch`（M24ai納品の `Runtime/bank_cb` に対する差分）。

## 確認項目

1. 差分の確認：追加がすべて切替の内側にあること。
2. 回帰：`R_AI_*`・`R_PZ_*`・`R_N_*` の再実行が固定ハッシュと一致すること。
3. 金融部門：`accounting_journal.csv` と `Cash_Annual.csv` から現金増減を作り直し、配当上限が手元現金を超えないこと。
4. 復旧：`Raw/Risk_Events/` と `5fa8272d` の `Parameters.json` だけから、未復旧残高・実修復を作り直すこと。
5. 二重計上：復旧の実行量が投資の実物から一度だけ引かれ、修復が一度だけ足されること（`Kernel_ON_Annual.csv`）。
6. 停止6本：停止年の確定値で金融部門の現金が不足していること（`Logs/S_*.log`）。
7. 報告の表：`Data/` の生値からの再集計。
