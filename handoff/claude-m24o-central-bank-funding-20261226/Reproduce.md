# 再現手順

1. 依頼 `5f764481`、M24n `d3b7b29a`（その前提の固定成果）で実行段 `stages/bank_cb` を用意する。
2. `Overlay/` の NativeCredit.py、NativeLiquidity.py、NativeCB.py、NativeCBOps.py、AgentYear.py を実行段へ置く（差分は `*.diff`、NativeCBOps.py は新規）。fin_credit.py は M24n の Overlay、InvestFunds.py は M24m の Overlay のまま。
3. `Logs/seq24o.sh Logs/jobs.txt 2`、続けて `Logs/seq24o.sh Logs/jobs_rerun.txt 2`（`Logs/runcase.sh` を呼ぶ。パスは作業環境に合わせる）。POXQ、PIXQ、PFXQ、PFXF、PFXN は接続前の実行で、比較に使うのは POYQ、PIYQ、PFYQ、PFYF、PFYN。
4. 納品ルートで順に実行（RUNS は実行出力の親フォルダ、Python は -I -B）。
   - `Code/analyze.py RUNS`
   - `Code/curves.py RUNS`
   - `Code/checks.py RUNS`
   - `Code/checks_m24o.py RUNS`
   - `Code/raw_hashes.py RUNS Data/Raw_CSV_Hashes_M24o.csv`
   - `Code/collate.py RUNS STAGE BEFORE_DIR`
5. 生CSVは保存していない。`Data/Raw_CSV_Hashes_M24o.csv` のバイト数・SHA-256と照合する。M24nの再利用分はM24n側のハッシュ一覧を使う。
