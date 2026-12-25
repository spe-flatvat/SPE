# 再現手順（M24k）

1. 依存：固定M24j納品 `26acd4907b8ef3dabd33ed3b21b96ecd9c8bdcfd` とその依存（M24j/Reproduce.md）で実行環境を用意する。
2. `Overlay/AgentYear.py` と `Overlay/ExportDemand.py` を `stages/bank_cb` に置く（`ImportTax.py` ほかはM24jのまま）。差分は `Overlay/AgentYear.diff`。
3. 納品ディレクトリで `python3 -I -B Config/make_cases.py <M24j/Logs/seq24n_jobs_corrected.txt>`（`Config/Cases.csv`・`Reused_Cases.csv`・`Logs/jobs.txt`）。
4. 実行：`bash Logs/seq24k.sh Logs/jobs.txt 2`（40本、2並列で約45分。`runcase.sh` は `Logs/`。作業領域は /dev/shm。パスは実行環境に合わせる）。
5. 検査と集計（Pythonは `-I -B`）：
   - `Code/static_tests.py STAGE BEHAVIOR_RUN.py`
   - `Code/checks.py RUNS`
   - `Cases`と`Reused_Cases`を結合した `Data/All_Cases_M24k.csv`（case,policy,profile,label）で `Code/annual.py RUNS Data Data/All_Cases_M24k.csv`
   - `Code/effects.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24k.csv`
6. 生CSVは納品しない。ファイル別のサイズとSHA256は `Data/Raw_CSV_Hashes_M24k.csv`。再利用した固定結果（M24jの12本）の照合は `Results/Receipt_Collation.csv`。

補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定環境（3.12.16）とのバイト同一性は主張しない。
