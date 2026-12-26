# 再現手順

1. M24p `828e5a85996a1fe9427373caddb3520eea47a8ce` の実行段 `stages/bank_cb` を用意する（M24o＋M24p Overlay）。
2. `Overlay/` の AgentYear.py、CashBridge.py、NativeSS.py、NativeRebate.py（差分 `*.diff`）と新規 NativeDebtRoll.py、NativePensionDraw.py を置く。
3. `Logs/seq24q.sh Logs/jobs_trial.txt 1`、続けて `Logs/seq24q.sh Logs/jobs_main.txt 2`（`Logs/runcase.sh` を呼ぶ。パスは作業環境に合わせる）。対照の PBXQ/F/N、G* は M24o/M24p の実行出力。
4. 納品ルートで順に実行（RUNS は実行出力の親、STAGE は実行段、LEDGER は spe_agents のある Code。Python は -I -B）。
   - `Code/unit_repayment.py STAGE LEDGER > Results/Unit_Tests.csv`
   - `Code/analyze.py RUNS`
   - `Code/checks.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24q.csv`
5. 生CSVは保存していない。`Data/Raw_CSV_Hashes_M24q.csv` のバイト数・SHA-256と照合する。

実行環境は補償環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5）。固定Work環境（3.12.16）でのバイト一致は主張しない。

追加スイッチ（すべて既定OFF・未採用）: `SPE_DEBT_ROLL=ON`、`SPE_F_REPAY=ON`、`SPE_SS_PENSION_DRAW=DOMESTIC_BOND`。
