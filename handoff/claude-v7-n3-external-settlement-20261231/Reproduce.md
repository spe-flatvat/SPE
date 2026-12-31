# 再現手順

コード内の作業パス（`/home/claude/...`）は実行環境のものです。読み替えてください。

1. Plus `00f6ea50` の `handoff/chatgpt-v1-integrated-research-plus-20261231/Reproduce.md` の手順で実行ルートを作り、`Integrated.patch` を適用する。
2. `code/FX_Recycle.patch` を適用する。
3. ジョブ行は `config/b1.txt`（未修正ステージで実行する基準）、`config/r1.txt`、`config/r2.txt`。
4. 実行：`bash code/run.sh b1`（パッチ前）→ パッチ適用 → `bash code/run.sh r1 r2`
5. 集計と検査：`python3 -I -B code/analyze.py <runs> <Plusのdata/Annual.csv> <出力先>`
6. HTML：`python3 -I -B code/build.py <出力先> Comparison.html`

| 実行名 | 内容 |
|---|---|
| X_B_N3、X_B_SQ、X_B_F2 | 基準 0% |
| X_R_N3、X_R_SQ、X_R_F | 修正 0% |
| X_BM_* / X_RM_* | 基準 / 修正、−0.5% |
| X_RX_N3 | 外貨枠1,200兆円の感度（修正なし） |
| X_O_N3 | 切替OFFの確認 |
| X_R30_N3 | 30年の重複確認 |

`X_B_F`（`b1`のF主設定）は追加償還の照合で停止しました。原本索引と集計には含めず、`B_F2` で置き換えています。ログは `logs/run_b1.log` です。
