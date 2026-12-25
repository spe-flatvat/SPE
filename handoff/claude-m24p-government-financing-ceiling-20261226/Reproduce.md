# 再現手順

1. M24o `064cef360f64f51d0a75fb4b4be9be3228e8b349` の実行段 `stages/bank_cb` を用意する。
2. `Overlay/` の AgentYear.py、NativeGov.py、NativeGovernmentFunds.py を置く(差分は `*.diff`)。
3. `Logs/seq24p.sh Logs/jobs_trial.txt 2`、続けて `Logs/seq24p.sh Logs/jobs_main.txt 2`(`Logs/runcase.sh` を呼ぶ。パスは作業環境に合わせる)。対照の PBXQ/F/N は M24o の実行出力。
4. 納品ルートで順に実行(RUNS は実行出力の親フォルダ、Python は -I -B)。
   - `Code/analyze.py RUNS`
   - `Code/checks.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24p.csv`
5. 生CSVは保存していない。`Data/Raw_CSV_Hashes_M24p.csv` のバイト数・SHA-256と照合する。

年次曲線は `Data/Comparison_Annual_M24p.csv`(GDP・家計・税・未払・未調達)と `Data/Government_Financing_Ledger_M24p.csv`(枠・必要額・引受・残高・利払い・移転)。GDP寄与分解は `Data/GDP_Contribution_M24p.csv`。
