# 独立検算の入口（2026-12-27 09:00 JST以降の別工程）

今回の自己検査は独立検算ではない。検算者は `Code/analyze_ak.py` を使わず、下の項目を自分のコードで作り直す。

## 固定入力

- 依頼書：`5b276b45e045644b1f5500a092fea1f5fce136d3` `handoff/claude-m24ak-policy-allocation-crisis-request-20261227/Request.md`
- 本納品：このファイルを含むコミットの本フォルダ。`SHA256SUMS.txt` で実バイトを照合する。
- 比較元：`2aa1e96575d3ddc7dc542f056c4dfae9fd1df028`（M24aj）。
- コード差分：`Code/Diff.patch`（M24aj納品の `Runtime/bank_cb` に対する差分）。

## 確認項目

1. 差分の確認：追加がすべて切替の内側にあること（M24qの償還経路の修正も `SPE_F_ALLOC` の内側）。
2. 回帰：`AK_OFF_*` がM24ajの固定ハッシュと一致すること。
3. 原資：`Common_Base_Annual.csv` の売上税・仕入控除と現金回収割合から `Data/F_Allocation_Annual.csv` の原資を作り直すこと。
4. 配分台帳：予定50:50、停止年の繰延、再開後の解除、原資年の重複がないこと。
5. 義務計上（AC・ACS）：`ledger.csv` の `f_rebate_cash_benefit` と `repayments.csv` から未払残を作り直すこと。
6. 支払い機構（`AK_MT_CP_N3`）：`accounting_journal.csv` と政府預金から、還元・F償還・余剰償還が同じ現金を二度使っていないこと。
7. 正式本文：`9cb76462` の F §8.2・§9.3、N3 §4.2 と、実装した解釈（中間層＝家計全体、比較基準＝広基化の純納付、発動基準は未定義）の当否。
8. 報告の表：`Data/` の生値からの再集計。
