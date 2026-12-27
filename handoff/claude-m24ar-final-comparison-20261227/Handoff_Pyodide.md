# Pyodide別管制への引継ぎ（M24ar）

本納品ではPyodide実装も実機の動作確認もしていない。

## 固定入口

- 実行：`bash Repro_Code/repro.sh PKG_DIR ROOT JOBS_FILE Config 2`
- 条件：`Config/Public_Candidate_Profile.json`（スイッチは環境変数。`SPE_WEDGE_SOLVER=ENDPOINT` を含む）
- 本体：`PKG_DIR/Run.sh` → `ROOT` の段階実行 → `stages/bank_cb/AgentYear.py`

## 依存

- パッケージの指定：`requirements.txt`（numpy 2.3.5、pandas 2.2.3、scipy 1.17.0、openpyxl 3.1.5）
- **実行環境は指定と違う**：Python 3.13.18、numpy 2.5.3、pandas 3.0.5、scipy 1.18.1、openpyxl 3.1.5
- `scipy` は `WedgeSolve.py` と `IncomeProduction.py` が使う

## ブラウザで動かすときの障害になりそうな点

- 入口がbashで、段階ごとに別のPythonプロセス（subprocess）を起こす
- 作業ディレクトリと環境変数に依存する
- 1ケースはこの環境で約1.5〜7分

## ネイティブ比較の期待値

- 対象：`comparison_targets` の24本
- 出力の実バイトSHA-256：`Results/Raw_Run_Hashes.csv`
- 数値：`Data/Public_Candidate_Annual.csv`
- 版や浮動小数の実装が違うとバイト一致しない可能性がある。数値比較の許容幅は別管制で決める。記帳順の感度では、解き方の違いで最大約0.00025兆円の差が出た
