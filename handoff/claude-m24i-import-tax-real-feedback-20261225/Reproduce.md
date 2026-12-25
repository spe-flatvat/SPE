# 再現手順
1. 依存：固定M24h納品 58dfc267… とその依存（M24h/Reproduce.md）で実行環境を用意する。
2. Overlay/ の6ファイル（ImportTax, AgentYear, VolumeMeasure, NativeTrade, TaxSettlement, NativeRebate）を stages/bank_cb に置く（他はM24hのまま）。
3. Logs/seq24m_run_order.sh を順に実行（46本、約100分、直列。runcase.sh は Logs/）。
4. 納品ディレクトリで：Code/static_tests.py STAGE → Config/make_cases.py → Code/annual.py（全ケースCSV）→ Code/checks.py RUNS → Code/effects.py RUNS → Code/Build_UI_M24i.py OUT → Code/raw_hashes.py。Pythonは -I -B。
5. 照合：Data/Raw_CSV_Hashes_M24i.csv。再利用runは M24h・M24g のハッシュ表。
