# 再現手順

コード内の作業パス（`/home/claude/...`）は実行環境のものです。読み替えてください。

1. 前回版の研究ステージを用意する（`61a3f00f` の `handoff/claude-v1-investment-capacity-response-20261231/Reproduce.md`）。
2. ステージの `stages/bank_cb/AgentYear.py` と `CapitalPrice.py` を `code/` の版に置き換える。
3. ジョブ行は `settings/jobs/n1.txt`〜`n4.txt`（`code/jobs.py` が作成）。
4. 実行：`bash code/run.sh n1 n2 n3 n4`（基盤は `engine/m24_v1`、2並列、18本）。
5. 集計：`python3 -I -B code/analyze.py <今回のruns> <前回版のruns> <−0.5%基準のruns> <人口CSV> <Plus統合研究のdata/Annual.csv> <出力先>`
6. HTML：`python3 -I -B code/build.py <出力先> code/page.html Comparison.html`
7. 相対価格：`evidence/relprice.py` を `fcm1n.xlsx`・`fcm1rn.xlsx` のあるフォルダーで実行（原本は `handoff/rp024-b11-1-capital-evidence-20261217/raw/`）。

| 実行名 | 内容 |
|---|---|
| X_R_* / X_RM_* | 研究候補、0% / −0.5% |
| X_R30_* | 30年の重複確認 |
| X_S_SQ、X_L_SQ、X_RL_SQ、X_RLO_SQ、X_RHI_SQ | 要因の切り分け |
| X_GS_SQ、X_RS_SQ | 能力1.2倍の診断 |
| X_O_SQ、X_O_N3 | OFF互換の確認 |
| 前回版 X_G_*、X_H_*、X_K_* | 基準、二重適用除去のみ、前回の限定修正（0%） |
| さらに前の X_C_* | −0.5%の基準 |
