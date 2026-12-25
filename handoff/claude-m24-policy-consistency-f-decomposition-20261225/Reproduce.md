# 再現手順（M24）
前提: M22直接起動基盤に、累積オーバーレイ → M23 → M24（A/C成長ゲート、`Apply_Overlay_M24.sh`）→ 本フォルダの `Overlay/tax_policy.py`（M23のLAW・LTGコード＋M24診断ゲート `SPE_M24_F_RATES`。sha256は `Config/Overlay_Ledger_M24.csv`）を適用済みの実行ルート。実行は逐次のみ。Pythonは常に `-I -B`。空きディスク1GB以上。
1. 実計算（各90〜120秒）: `bash Run_M24.sh ROOT POLICY TAG GROWTH LAW FRATES [FSTART]`
   - 回帰: `Run_M24.sh ROOT F M24RF0 -0.005 OFF ''`
   - F税率をSQ税率に置換（0%）: `Run_M24.sh ROOT F M24FS0 0.0 OFF SQ`、食料品1%除去: `... NO_FOOD1`、2033年5%除去: `... NO_CUT33`、医療広基化除去: `... NO_BROAD`
   - F起算4月: `Run_M24.sh ROOT F M24FA0 0.0 OFF '' APR`
   - LAW年度近似: `Run_M24.sh ROOT SQ M24YQ0 0.0 LAW_YEAR ''`（N3も同様）
   - 基準・LAWありは M25 の `Run_M25.sh`（SQ/F/N3、0%・−0.5%、`LAW`＝SPE_M23_FOOD_VAT=LAW）。
2. 年次: `python3 -I -B Code/annual.py RUNS Data Config/Cases.csv` → 出力を `Annual_Comparison_M24.csv`／`Run_Summary_M24.csv` に改名。
3. `Code/rate_audit.py RUNS Data/Rate_Audit_M24.csv` → `Code/decomp.py` → `Code/summarize_m24.py` → `Code/stage_compare.py ..（handoffの親）Data/Stage_Comparison_M24.csv` → `Code/m24_checks.py RUNS Results` → `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24.csv`。
4. UI: `python3 -I -B Code/Build_UI_M24.py UI/Comparison_M24_Standalone.html Results/UI_Data_M24_policy_consistency.json`。`?selftest` でタイトルが `SELFTEST PASS`（16項目）。
生CSVは格納せず、Data/Raw_CSV_Hashes_M24.csv に記録。環境は補完環境（固定Work環境ではない）。
