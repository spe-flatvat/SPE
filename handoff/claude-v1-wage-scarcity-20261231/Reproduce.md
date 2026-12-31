# 再現手順

コード内の作業パス（`/home/claude/...`）は実行環境のものです。読み替えてください。

1. `55e8801e` の `handoff/claude-v1-capital-target-investment-20261231/Reproduce.md` でステージを用意する。
2. `stages/bank_cb/` に `code/AgentYear.py` と `code/WageScarcity.py` を置く。
3. ジョブ行は `settings/jobs/w0.txt`〜`w4.txt`（`code/jobs.py` が作成。w0はOFF確認でw1の実行名を分けたもの）。
4. 実行：`bash code/run.sh w1 w2 w3 w4 w0`（基盤は `engine/m24_v1`、2並列、16本）。
5. 集計：`python3 -I -B code/analyze.py <今回のruns> <0%基準のruns> <−0.5%基準のruns> <人口CSV> <出力先>`
6. HTML：`python3 -I -B code/build.py <出力先> code/page.html Comparison.html`

| 実行名 | 内容 |
|---|---|
| X_W_* | 賃金反応のみ |
| X_WK_* / X_WKM_* | 賃金反応＋投資接続、0% / −0.5% |
| X_WKS_SQ、X_WKH_SQ、X_WKA_SQ | 弾力性の併用、係数1.0、λ=0 |
| X_WK30_* | 30年の重複確認 |
| X_WO_* | OFF互換の確認 |

`logs/run_w1.log` の「O_SQ already exists」は、前回の実行名と重なったため起動しなかった2本です。名前を変えてw0で実行しました。
