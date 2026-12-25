# 再現手順（M24）
前提: M22直接起動基盤を Setup.sh で用意した ROOT に、累積オーバーレイ（claude-m22-cumulative-integration-20261225）→ M23のオーバーレイ（claude-m22-ac-sensitivity-20261225/Apply_Overlay_AC.sh）の順に適用済み。実行は逐次のみ（共有 fiscal-source.git）。Python は常に `-I -B`。ディスクは1実行あたり作業領域を含め数百MB要るため、空きが1GB未満なら自分の一時ファイルを整理してから実行する。
1. `bash Apply_Overlay_M24.sh ROOT`（`--verify` で確認のみ）。基底SHAが想定外なら中止。
2. 実計算: `bash Run_M24.sh ROOT growth SQ GMQ -0.0025`、`... growth SQ G0Q 0.0`、`... series:A SQ TAQ`、`... series:C SQ TCQ`、F／N3も同様。既定は `default`、経路指定は `route:<名>`。出力 `ROOT/runs/X_<TAG>`（各105〜155秒）。診断は `SPE_AC_TRACE=<file>`（読取トレース）、`SPE_AC_OPTIONS_DUMP=<file>`（実効入力）。
3. 年次データ: `python3 -I -B Code/annual.py ROOT/runs OUT Config/Cases.csv` → Annual_Comparison.csv／Run_Summary.csv（納品名は `_M24`）。`python3 -I -B Code/summarize_m24.py`（配送ルートで実行）。
4. 検査: `python3 -I -B Code/m24_checks.py ROOT/runs Results`（Logs/Effective_opt_*.json を読む）。
5. UI: `python3 -I -B Code/Build_UI_M24.py UI/Comparison_M24_Standalone.html Results/UI_Data_M24.json`。`?selftest` を付けて開くとタイトルが `SELFTEST PASS`。
生CSVは格納せず、`Data/Raw_CSV_Hashes_M24.csv` にバイト数とSHA256を記録。環境は補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）で固定Work環境ではない。
