# 再現手順

前提は M-26b(Commit `e5f5ed34a957ecdb80b8458a37c79540b4ee5826`)と同じ基準ステージです。実行環境側のパスを使うため、このフォルダだけでは完結しません。

1. 基準ステージ: M24系の `build.sh` → `apply_divbracket.py` → M-26b の `code/apply_m26b.py <stage>`。
2. 相殺の実行は、そのコピーに `python3 code/apply_netcur.py <stage_net>` を適用します。差分は `code/Stage_Diff.patch`。
3. 設定は `settings/jobs_*.txt`(生成は `code/jobs.py`)。実行は `code/batch.sh <stage> <runs> <jobs>` で、正式ステージは実行後に復元されます。
   - `jobs_check`・`jobs_saidx`: ステージ(M-26bのみ)
   - `jobs_net`: 相殺ステージ
4. 対照と M-26b の実行は再計算せず、固定原本を参照します(`results/Base_Reference.csv`、`Raw_Index.csv`)。
5. 集計(`code/` のスクリプト):
   - `unid_flows.py <対照dir> UNID_Flows_Control.csv <12ケース>`
   - `classes.py <flows> <M-26bのunid_decomposition.csv> <fixed> <runs> <m26b> <out>`
   - `compare_f.py <runs> <fixed> <m26b> <out>` → `write_comparison_f.py <out> Comparison.md`
   - `checks_all.py <正式code> <runs> <out.csv>`、M-25fの`analyze.py`(候補12ケース)
   - `check_links_f.py`、M-26bの`unid_balance.py`
6. 固定Commitの照合: `python3 code/verify.py <新しいチェックアウト>`。
