# Reproduce.md｜B12-5独立検算 再現手順（DRAFT）

## 固定入力
- 依頼書 `cb22f7c3c34036959988935734acba5d08155b82`（work/chatgpt-handoff）／B12-5成果 `72b5b97eaab7b952d480ad9122d648fd19c0c97d`（52ファイル、SHA256SUMS 0不一致を取得後に確認）
- Claude B12-4 `23ce731d049bc1780b58905f2ffde58b9df08428`、B11-5 `15845e17…`、B11-4固定エンジン、F1、B10/B11/B12-2/3固定成果（Check.py の R-SRC が git show でレシート照合）

## 手順
1. `Code/Run_Repro.sh`（環境変数で固定入力パスを指定）。B12-5固定の `Run_Common.py` を**無改変**で、OFF（B11-5再現）・ON（`--common-income`）を各2回、並列1で実行。各回 3政策×30年＝90年次＋内部VAT_OFF 90年次。
2. 固定 `Analyze_Common.py` で追加検証を再生成（39ファイル）。
3. `Code/Check.py <ROOT> <OUT>`（`python3 -I`）が独立検算（自前の式・自前の計数）を実行し `Results/` と `Checks.csv` を出力。

## 結果（実測）
- 実行時間: OFF 45.94 s / 44.14 s、ON 45.67 s / 41.83 s（2コア）。
- native 9原本（Schedule/Dependencies/Validation/Annual_BASE/Fiscal_BASE/Annual_VAT_OFF/VAT_Trace/Cash_Sources/Social_Contributions）が納品原本と**実バイト一致**、実行1＝実行2（決定的）。Analyze再生成39/39バイト一致。固定検証 6,678件/回・失敗0、追加検証23,262件・失敗0。
- 再現照合と独立検算は別計上（再現＝同一コードの再実行、独立＝自前コード）。

## 環境適応（結果に影響しない）
- 本環境は Python 3.13（納品は3.12）。raw.githubusercontent.com が遮断されるため、`curl` を git show で代替するshim（ローカルクローンのCommitから同一バイトを供給）を使用。ネットワーク取得物の改変なし。
- 固定原本・依存原本は無改変。新規感度・反実仮想ランは実行していない。
- Repro/ には再現ラン1の主要台帳（Annual_BASE/Fiscal_BASE/Annual_VAT_OFF/VAT_Trace、OFF/ON）と旧VATパイロット差分のみ同梱（他は固定成果と同一バイトであることを Check.py R-* で確認済み、重複同梱しない）。
