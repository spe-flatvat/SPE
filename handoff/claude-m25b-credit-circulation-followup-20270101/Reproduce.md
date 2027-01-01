# 再現手順

前提：v7.0実行環境（stages/bank_cb）と固定入力 chatgpt-v7-final-execution-20261231/inputs。実行環境はPython 3.13、numpy 2.5.3、pandas 3.0.5。

1. 未改造の stages/bank_cb に適用：`python3 -I -B code/apply_m25b.py <bank_cbのパス>`（M25B.py を同じ場所からコピーする）
2. ジョブ作成：`python3 -I -B code/jobs2.py <config/Representative.txt> <群別CSV出力先> jobs_all.txt`
   実行に使ったジョブは code/jobs_all.txt（72行＝実行した全ラン）。
3. 実行：`bash code/run.sh jobs_all.txt 2`（run.sh 内のパスは環境に合わせる）
4. 同一性：`python3 -I -B code/identity.py <runs> identity.csv`（716a6dcb を持つgit cloneが必要）
5. 比較・検査：`python3 -I -B code/compare2.py <正式Checks.pyのdir> <M-25b raw> <runs> <群別CSV> <M-25b data/groups> <出力先>`

初回のFULLは、常にゼロの出力列が4本増えていた。列を条件付きに直し、FULLとNETINTMXを再実行した。results/run_log.txt の末尾が再実行分で、NETINTMX_M05_N3はシェルの時間切れで一度中断し、単独で再実行した。

原本：
- 新規の59ランは raw/<TAG>/ に全CSV。群別表は data/groups/。
- V0・FULL（12ラン）と NETINTMX_ZERO_N3 は既存原本とバイト一致のため再格納しない。716a6dcb の handoff/claude-m25b-corporate-credit-20270101/raw/ の V0_*/CTRL_*、FULL_*、NETINT_ZERO_N3 を参照する。
- NET・INT の比較値も同じ固定原本から取得した。
- Manifest.csv：本フォルダの全ファイル（自身を除く）のサイズとSHA-256。
