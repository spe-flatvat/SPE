# Reproduce.md｜B12-6独立検算 再現手順（DRAFT）

## 固定入力
依頼書 `17bae683060fe94e17e4154c95713f474f735079`（work/chatgpt-handoff）／B12-6成果 `6da3e3ebb48829176623df70527a0471a795ae3c`（46原本）／B12-5成果 `72b5b97e…`／B12-2成果 `ef855fca…`／B11-4固定エンジン・F1・固定キャッシュ（Source_Receipts.csv の13件を R-SRC が git show で照合）。

## 手順
1. `Code/Run_Repro.sh`（環境変数で固定入力を指定）。B12-6固定の `Run_Cycle.py` を**無改変**で OFF・ON 各2回、並列1で実行（各90年次＋必須VAT_OFF補助90年次）。
2. 固定 `Analyze_Cycle.py` で出力32ファイルを再生成（実バイト照合）。
3. `python3 -I Code/Check.py <ROOT> <OUT>`（自前コード。固定のAnalyze/Run/Trace は読み込まない）。

## 実測
- 実行時間: OFF 29.48 s / 27.78 s、ON 29.24 s / 29.81 s（2コア。納品記録の OFF 40.77 s / ON 38.89 s とは機械差）。
- native 8原本×OFF/ON、固定 Patches.json、Analyze再生成32/32が納品原本と実バイト一致。実行1＝実行2。固定検証 6,678件×2・追加5,142件・失敗0（Verification.json）。
- 再現（同一コード）と独立検算（自前）、内部評価（必須VAT_OFF補助）は別計上。

## 環境適応（結果に影響しない）
Python 3.13（納品は3.12）。raw.githubusercontent.com遮断のためcurl代替shim（ローカルクローンからgit showで同一バイトを供給）。固定原本・依存原本は無改変。新規感度・反実仮想ラン・モデル変更・再較正・全系列再計算は実行していない。Repro/ には再現ラン1の主要台帳8本のみ同梱（他は固定成果と同一バイトであることを Check.py が実バイトで確認、重複同梱しない）。

## 補足
Check.py の A7（パッチ項目数の差）は B12-5 の ON 再実行作業木（`B125ON`。B12-5固定の Run_Common.py --common-income を別途実行したもの）を参照する。作業木が無い場合はこの1件のみINFOの参照先が欠ける（判定に影響しない）。
