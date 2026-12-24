# Interface
入口：`Apply_Overlay.sh ROOT [--verify]`、`Run_Integrated.sh ROOT PROFILE [CASEFILE]`（逐次のみ。共有の fiscal-source.git を使うため並列不可）。
設定：`Config/Profiles.csv`（プロファイル、環境変数、採否区分）、`Config/Overlay_Ledger.csv`、`Config/Dependency_Ledger.csv`、`Config/Cases.csv`、`Config/Pairs.csv`、`Config/M22_Pins.txt`、`Config/Representative_SQ.txt`。
オーバーレイ：`Overlay/*.py`（10ファイル、bank_cb ステージ用、元SHA→統合SHAは台帳）。
コード：`Code/annual.py`（年次比較）、`Code/effects.py`（候補別効果）、`Code/integ.py`（統合検査）。
データ：`Data/Annual_Comparison.csv`、`Run_Summary.csv`、`Candidate_Effects.csv`、`Data_Dictionary.csv`。結果：`Results/Checks.csv`、`Compare_fixed_original_*.csv`。
変更点：NativeROW.py のCLR按分診断出力（ON時のみ `lin_*` 列を ROW_Capacity.csv に追加）。他の挙動変更なし。
