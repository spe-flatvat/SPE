# 再現手順

1. 依頼 `0d3fbddf`、M24m `e0e98d48`（およびそのM24l）の固定成果で実行段 `stages/bank_cb` を用意する。
2. `Overlay/` の NativeCredit.py、fin_credit.py、NativeLiquidity.py を実行段へ置く（差分は `*.diff`）。AgentYear.py と InvestFunds.py は M24m の Overlay のまま。
3. `Logs/jobs.txt` の各行（TAG POLICY ENV…）を `Logs/seq24n.sh Logs/jobs.txt 2` で実行する（`Logs/runcase.sh` を呼ぶ。パスは作業環境に合わせる）。
4. 納品ルートで次を順に実行する（RUNS は実行出力の親フォルダ、Python は -I -B）。
   - `Code/analyze.py RUNS`
   - `Code/curves.py RUNS`
   - `Code/checks.py RUNS`
   - `Code/checks_m24n.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24n.csv`
   - `Code/collate.py RUNS STAGE BEFORE_DIR`
5. 生CSVは `Data/Raw_CSV_Hashes_M24n.csv` のバイト数・SHA-256と照合する。
