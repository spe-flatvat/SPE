# 再現手順（M24g）
前提：M24fの再現手順で実行段（stages/bank_cb）を構築（固定 15d5cfd1）。固定Work環境（Python 3.12.16）ではなく代替環境（3.13.18 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1）で実行したため、固定原本とのバイト一致は主張しない。
1. `Overlay/` の3ファイルを実行段へ置く（AgentYear.py は置換、他は追加）。
2. `Logs/runcase.sh` を作業根に置き、`seq24h_run_order.sh`（22本）→ `seq24i_run_order.sh`（4本）→ `seq24j_run_order.sh`（1本）の順に直列実行。
3. 納品根で：`python3 -I -B Code/annual.py <runs> Data Config/Cases.csv`、出力を `*_M24g.csv` に改名 → `Code/checks.py <runs>` → `Code/effects.py <runs>` → `Code/test_recovery.py <stage> <fce Code dir>` → `Code/Build_UI_M24g.py UI/Comparison_M24g_Standalone.html`。
   `Old_Criteria_Under_Candidate_M24g.csv` と `F_Rebate_Connection_M24g.csv` は `Code/post_hoc.py <runs>` で作る。
生CSVは保存しない。`Data/Raw_CSV_Hashes_M24g.csv`（ケース・ファイル・バイト数・SHA256）と照合する。M24fの生CSV（対照・再測定の入力）はM24fの固定ハッシュと照合済み（Logs/M24f_raw_collation.log）。
