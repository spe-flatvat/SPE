# 再現手順

コード内の作業パス（`/home/claude/...`）は実行環境のものです。読み替えてください。

1. `6204bd4a` の `handoff/claude-v1-wage-scarcity-20261231/Reproduce.md` でステージを用意する。
2. `stages/bank_cb/` に `code/` の `AgentYear.py`、`StructPrice.py`、`PriceCost.py`、`WageScarcity.py` を置く。
3. ジョブ行は `settings/jobs/p1.txt`〜`p4.txt`（`code/jobs.py` が作成。p4はp1の中断2本の再実行）。
4. 実行：`bash code/run.sh p1 p2 p3 p4`（基盤は `engine/m24_v1`、2並列）。
5. 集計：`python3 -I -B code/analyze.py <runs> <0%基準のruns> <−0.5%基準のruns> <人口CSV> <出力先>`。`<runs>` には前回の `X_W_*`、`X_WK_*` も必要。
6. HTML：`python3 -I -B code/build.py <出力先> code/page.html Comparison.html`

| 実行名 | 内容 |
|---|---|
| X_P_* / X_PM_SQ | 価格転嫁のみ、0% / −0.5% |
| X_PW_* | 転嫁＋賃金反応 |
| X_PWK_* | 転嫁＋賃金反応＋投資接続 |
| X_PT1_SQ、X_PS_SQ | θ=1、φ=0.8かつθ=0 |
| X_P30_SQ | 30年の重複確認 |
| X_PO_* | OFF互換の確認 |

`logs/run_p1.log` は時間切れで中断した実行を含みます。中断した `PWK_SQ`、`PO_SQ` の途中出力は削除し、p4で実行しました。`logs/run_p4.log` が正です。
