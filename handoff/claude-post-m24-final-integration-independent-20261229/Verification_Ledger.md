# 独立検算台帳

| No | 項目 | 方法 | 根拠ファイル | 判定 |
|---|---|---|---|---|
| V01 | 固定納品の実バイト | サイズ・SHA-256 | `Fixed_Delivery_Custody.csv` | 124件一致。目録外4件（目録自体と状況メモ） |
| V02 | 実行設定の差分 | M24at設定との項目比較（30条件） | `Code/cfg.py` | 追加指定のみ。削除・政策変更なし |
| V03 | 切指定の再現 | 1条件を再実行 | `Rerun_Byte_Comparison.csv` | 106/106一致 |
| V04 | 重点6条件の再現 | 再実行し比較 | `Rerun_Numeric_Comparison.csv` | 数値差あり。環境差と整合（未確定） |
| V05 | 固定検査・切替規則 | 納品の `checks.py` を再実行出力へ適用 | `Rerun_Checks_*.csv` | 不合格0 |
| V06 | 監査（A/B/C/F） | 納品の `audit.py` を再実行出力へ適用 | `Rerun_Audit_Checks.csv` | 不合格0 |
| V07 | 30条件の再集計 | 自作の集計 | `Reaggregation_Checks.csv`、`Comparison_Cases.csv` | 不一致0 |
| V08 | A比率の意味 | 台帳から再計算 | `External_Bid_Share.csv` | 表示の修正が必要 |
| V09 | B | 企業利益台帳 | `Dividend_Settlement.csv` | 裁定01に適合 |
| V10 | C担保控除・拘束 | コード確認と控除額の再計算（SQ・F） | Report 4.3 | 適合。年次近似の開示が必要 |
| V11 | C単独の寄与 | 同一環境のCなし対照3件 | `Lending_Isolation*.csv` | 国債引受差0 |
| V12 | 期末の自己資本・信用 | 固定年次表と再実行台帳 | `Late_Horizon_Bank_Scan.csv` | 解釈上の重要な制約 |
| V13 | F50:50 | 台帳 | `Reaggregation_Checks.csv` | 現行規則に適合 |
| V14 | 生CSV 3,149件 | 取得不可 | — | 未検証 |
| V15 | 公開固定環境 | 利用不可 | `Config/Environment.txt` | 未実施 |

V05・V06の検査スクリプトは納品側のもの（`checks.py` はClaude由来）を再利用しており、検査の観点自体は独立ではない。V07・V08・V11・V12は本検算で追加した。

## 再現手順

1. M22パッケージ `9a96881749a195dc739e938c9da17b8ba026c015` の `Setup.sh` で実行先を作る。
2. `stages/bank_cb` を `990f3906b00ad9e8817e0d922f7f8b4aa6f7ae16` の `Runtime/bank_cb` に置き換え、納品の `Code/Retained_Collateral.patch` を適用する。
3. 納品の `Code/run.sh` に `Config/Jobs.txt` と、M24at `9266075115c45552bc2f370f5f7e429e30007606` の `Config/` を渡して実行する。
4. `Code/` の比較・集計スクリプトは、本検算の作業配置（`r/`＝固定物、`root/`＝実行先、`ver/`＝検査先）を前提とする。
