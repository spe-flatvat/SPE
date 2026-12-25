# 再現手順（M24c）
前提：M22直接起動基盤＋累積オーバーレイ＋M23・M24・M24bのオーバーレイに、本フォルダの `Overlay/AgentYear.py` と `Overlay/FBaseInput.py` を適用（sha256は `Config/Overlay_Ledger_M24c.csv`）。実行は逐次のみ。Pythonは常に `-I -B`。
1. 単体テスト（実走なし）：`python3 -I -B Code/test_fbaseinput.py STAGE_DIR`（`Logs/test_fbaseinput.log`）
2. 実計算（各約100秒）：`Run_M24c.sh ROOT TAG POLICY GROWTH [BASE_CSV]`。実行順は `Logs/seq24e_run_order.sh`。
   - 回帰：`C24R1 F -0.005`（CSV未設定）、SQ不変：`C24S0 SQ 0.0 Data/F_Base_Input_EDU_UpperBound_M24c.csv`、教育上限診断：`C24E0 F 0.0 …`、`C24EM F -0.005 …`
   - 基準（再利用）：G0F、IF0、G0Q（M25・M22納品）
3. 年次・検査：`Code/annual.py RUNS Data Config/Cases.csv`（出力を `_M24c` に改名）→ `Code/m24c_checks.py RUNS Results` → `Code/numeric_cmp.py RUN_A RUN_B Policy_Tax.csv:identified_vat` → `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24c.csv`
4. UI：`Code/Build_UI_M24c.py UI/Comparison_M24c_Standalone.html Results/UI_Data_M24c.json`（`?selftest` で SELFTEST PASS、21項目）
生CSVは格納せず、`Data/Raw_CSV_Hashes_M24c.csv` に個別SHA・サイズ。環境は補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）で、固定Work環境ではない。
