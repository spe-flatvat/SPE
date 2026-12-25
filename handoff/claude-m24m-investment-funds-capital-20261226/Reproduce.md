# 再現手順（M24m）

1. 依存：固定M24l納品 `fb556604494fb7652a7195629357e3e3e42a2eb1` とその依存（M24l/Reproduce.md）で実行環境を用意する。
2. `Overlay/` の `AgentYear.py`・`InvestFunds.py`（新規）を `stages/bank_cb` に置く。他の適用コードはM24lのまま。差分は `Overlay/AgentYear.py.diff`。
3. 納品ディレクトリで `python3 -I -B Config/make_cases.py`（`Config/Cases.csv`・`Logs/jobs.txt`。外需経路CSVは `Config/Export_Path_M24j_SQ.csv`。ジョブ行のパスは実行環境に合わせる）。
4. 実行：`bash Logs/seq24m.sh Logs/jobs.txt 2`（2並列。`runcase.sh` は `Logs/`。作業領域は /dev/shm）。
5. 検査と集計（Pythonは `-I -B`。RUNS＝実行結果、STAGE＝`stages/bank_cb`）：
   - `Code/static_tests.py STAGE`
   - `Code/gdp.py RUNS`
   - `Code/checks.py RUNS`
   - `Code/annual.py RUNS`
   - `Code/effects.py`
   - `Code/collate.py RUNS STAGE 変更前AgentYear.py`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24m.csv`
6. 生CSVは納品しない。ファイル別のサイズとSHA256は `Data/Raw_CSV_Hashes_M24m.csv`。

補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定環境（3.12.16）とのバイト同一性は主張しない。
