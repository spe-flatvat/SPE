# 再現手順（M24b）
前提: M22直接起動基盤＋累積オーバーレイ＋M23＋M24（A/C成長ゲート）＋M24の `tax_policy.py`（診断ゲート）に、本フォルダの `Overlay/AgentYear.py`・`Overlay/NativeRebate.py`（`BROAD_DIRECT` 追加。sha256は `Config/Overlay_Ledger_M24b.csv`）を適用。実行は逐次のみ。Pythonは常に `-I -B`。空きディスク1GB以上。
1. 実計算（各100〜125秒）: `bash Run_M24b.sh ROOT TAG GROWTH BASIS GATE [REFCSV]`
   - 例（0%・広基化税基準・ゲートOFF診断）: `Run_M24b.sh ROOT B24BR0G 0.0 BROAD_DIRECT OFF`、ゲートON: `... B24BR0 0.0 BROAD_DIRECT ON`、−0.5%は GROWTH=-0.005、+0.5%は 0.005。
   - SQ_CONS: `... B24SC0 0.0 SQ_CONS ON`、TAX4_REF: `... B24TX0 0.0 TAX4_REF ON RUNS/X_G0Q/Tax_Sources.csv`。
   - 回帰（還元フラグなしのF −0.5%）は M25 の `Run_M25.sh ROOT F B24RF1 -0.005 OFF` 相当（`Logs/seq24d_run_order.sh` に実行順）。
2. 年次: `Code/annual.py RUNS Data Config/Cases.csv`（出力を `Annual_Comparison_M24b.csv` / `Run_Summary_M24b.csv` に改名）→ `Code/rebate_ledger.py RUNS Data/Allocation_Rebate_Ledger_M24b.csv` → `Code/m24b_checks.py RUNS Results` → `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24b.csv`。
3. UI: `Code/Build_UI_M24b.py UI/Comparison_M24b_Standalone.html Results/UI_Data_M24b.json`。`?selftest` で `SELFTEST PASS`（19項目）。
生CSVは格納せず、Data/Raw_CSV_Hashes_M24b.csv に記録。環境は補完環境（固定Work環境ではない）。
