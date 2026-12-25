# 再現手順（M24l）

1. 依存：固定M24k納品 `56545818d73470bcb22726e6ba66ec976d27e97a` とその依存（M24k/Reproduce.md）で実行環境を用意する。
2. `Overlay/` の `AgentYear.py`・`RowSettlement.py`（新規）・`NativeROW.py`・`NativeROWFunding.py` を `stages/bank_cb` に置く。`ExportDemand.py` はM24kのまま（差分0）。差分は `Overlay/*.diff`。
3. 納品ディレクトリで `python3 -I -B Config/make_cases.py ../claude-m24k-export-demand-investment-20261226/Logs/jobs.txt "$PWD/Config/Export_Path_M24j_SQ.csv"`（`Config/Cases.csv`・`Reused_Cases.csv`・`Logs/jobs.txt`。CSVのパスは実行環境に合わせる）。
4. 実行：`bash Logs/seq24l.sh Logs/jobs.txt 2`（2並列。`runcase.sh` は `Logs/`。作業領域は /dev/shm。パスは実行環境に合わせる）。
5. 検査と集計（Pythonは `-I -B`）：
   - `Code/static_tests.py STAGE`
   - `Code/checks.py RUNS`
   - `Code/annual.py RUNS Data Data/All_Cases_M24l.csv`
   - `Code/effects.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24l.csv`
6. 生CSVは納品しない。ファイル別のサイズとSHA256は `Data/Raw_CSV_Hashes_M24l.csv`。再利用した固定結果9本の照合は `Results/Receipt_Collation.csv`。

補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定環境（3.12.16）とのバイト同一性は主張しない。
