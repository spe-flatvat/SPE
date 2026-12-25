# 再現手順（M24h）
前提：M24gの再現手順（固定 2b4a149f）で実行段 stages/bank_cb を構築。代替環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1）で実行し、固定Work環境（3.12.16）の原本とのバイト一致は主張しない。
1. `Overlay/` の5つの .py を実行段へ置く（3つは置換、2つは追加）。
2. `Logs/runcase.sh` を作業根へ置き、`seq24k_run_order.sh`（32本）→ `seq24l_run_order.sh`（8本）を直列実行。
3. 納品根で順に：`Config/make_cases.py` は実行順で出来たものが Config に固定済み。`cat Config/Reused_Cases.csv; tail -n +2 Config/Cases.csv` を結合した表で `Code/annual.py <runs> Data <表>`（出力を *_M24h.csv に改名）→ `Code/checks.py <runs>` → `Code/effects.py <runs>` → `Code/static_tests.py <stage> <fce Code dir>` → `Code/Build_UI_M24h.py UI/Comparison_M24h_Standalone.html`。
生CSVは保存しない。新規40本は `Data/Raw_CSV_Hashes_M24h.csv`、再利用分はM24g・M24fの固定ハッシュと照合する。
