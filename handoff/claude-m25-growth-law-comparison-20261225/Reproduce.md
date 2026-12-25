# 再現手順（M25）
前提: M22直接起動基盤に、累積オーバーレイ → M23（Apply_Overlay_AC.sh）→ M24（Apply_Overlay_M24.sh）を適用済み。`Overlay/tax_policy.py`（M23のLAW実装、sha256は Config/Overlay_Ledger_M25.csv）がステージに入っていること。実行は逐次のみ。Python は常に `-I -B`。空きディスクは1GB以上を確保する（満杯だと失敗する）。
1. 実計算: `bash Run_M25.sh ROOT SQ W0Q 0.0 ON`（LAWあり・0%）、`... SQ OP25Q 0.0025 OFF`（LAWなし・+0.25%）、`... SQ SQL3 default ON`（LAWあり・−0.5%）など。各 80〜130秒。FとN3も同様。
2. 年次: `python3 -I -B Code/annual.py ROOT/runs OUT Config/Cases.csv`（納品名は `_M25`）、`Code/summarize_m25.py`、`Code/law_effect.py`（配送ルートで実行）。
3. 検査: `python3 -I -B Code/m25_checks.py ROOT/runs Results`。
4. UI: `python3 -I -B Code/Build_UI_M25.py UI/Comparison_M25_Standalone.html Results/UI_Data_M25.json`。`?selftest` でタイトルが `SELFTEST PASS`。
生CSVは格納せず、Data/Raw_CSV_Hashes_M25.csv に記録。環境は補完環境で固定Work環境ではない。
