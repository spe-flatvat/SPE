# 再現手順

コード内の作業パス（`/home/claude/...`）は実行環境のものです。読み替えてください。

1. 前回版の研究ステージを用意する（`a3338be8` の `handoff/claude-v1-initial-accounts-utilization-20261231/Reproduce.md`）。
2. ステージの `stages/bank_cb/` の3ファイルを `code/` の版に置き換える。
3. ジョブ行は `settings/jobs/*.txt`。`code/jobs.py` は前回版の `settings/jobs/m1.txt` から作ります。
4. 実行：`bash code/run.sh m1 m2 d1 d2 m3 m4 d3 d4 d5`（基盤は `engine/m24_v1`、2並列）。
5. 集計：`python3 -I -B code/analyze.py <今回のruns> <前回版のruns> <人口CSV> <出力先>`
6. HTML：`python3 -I -B code/build.py <出力先> code/page.html Comparison.html`

| ジョブ | 内容 |
|---|---|
| X_G_* | 基準、非労働成長0% |
| X_K_* | 限定修正2件、0% |
| X_M_* | 限定修正2件、−0.5% |
| X_C_*（前回版） | 基準、−0.5% |
| X_H_*、X_J_SQ、X_P_N3 | 修正を1件ずつ |
| X_E_* | 診断 |
| X_*30_* | 30年の重複確認 |
| X_O_SQ、X_O_N3、X_O2_N3 | OFF互換の確認 |
