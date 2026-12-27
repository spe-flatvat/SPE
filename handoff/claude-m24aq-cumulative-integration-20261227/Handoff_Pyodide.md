# Pyodide別管制への引継ぎ

本納品ではPyodide実装も動作確認もしていない。

## 固定入口

- 実行：`bash Repro_Code/repro.sh PKG_DIR ROOT JOBS_FILE Config 2`
- 条件：`Config/Public_Candidate_Profile.json`（スイッチは環境変数）
- 本体：`PKG_DIR/Run.sh` → `ROOT` の段階実行 → `stages/bank_cb/AgentYear.py`

## 依存

- 固定の指定：`requirements.txt`（パッケージ内。numpy 2.3.5、pandas 2.2.3、scipy 1.17.0、openpyxl 3.1.5）
- **本納品の実行環境は指定と違う**：Python 3.13.18、numpy 2.5.3、pandas 3.0.5、scipy 1.18.1、openpyxl 3.1.5。この環境で、スイッチを切った出力はM24apと一致した。指定版では実行していない。
- `scipy` は `WedgeSolve.py`・`IncomeProduction.py` が使う。

## ブラウザで動かすときの障害になりそうな点

- 入口がbashで、段階ごとに別のPythonプロセス（subprocess）を起こす。
- 作業ディレクトリと環境変数に依存する。
- 1ケース約1〜7分（この環境）。反復の多いN3は長い。

## 比較対象

`Config/Public_Candidate_Profile.json` の `comparison_targets`（15ケース）。出力の実バイトSHA-256は `Results/Raw_Run_Hashes.csv`、数値は `Data/Public_Candidate_Annual.csv`。版が違うと実バイトは一致しない可能性があるので、数値の許容差は別管制で決める。
