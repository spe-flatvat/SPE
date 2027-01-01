# 再現手順

## 前提

- 固定DF成果 b37a1c501dbd2e2af0c27acedc6cfda52ad08c50 の handoff/claude-m25f-housing-cash-cost-20270102/（code、settings、Reproduce.md）。
- 正式v7.0の実行一式とM24の実行器は同Reproduce.mdのとおり。

## 手順

1. 固定DFの code/build.sh で研究stageを作る。
2. `python3 -I -B code/apply_divbracket.py <stage>`（M25DivBracket.py は同じフォルダに置く）。
3. stageを入れ替え、settings/ のジョブを実行し、終了後に正式stageへ戻す。
   - jobs_fix2.txt、jobs_p1.txt、jobs_p2.txt：DF 12ケース（修正ON）と DF −0.5% F のOFF 1件（jobs_p2内 RB_）
   - jobs_kern.txt：丸め方を変えた4実行
   - jobs_G.txt：OFF回帰5実行
   - jobs_trace.txt：配当上限の記録（先に code/trace_patch.diff を適用。SPE_C1_TRACE の保存先は環境に合わせる）
4. 既存ジョブに修正を使う場合は `SPE_M25F_DIVBRACKET=1` を足すだけ。
5. `python3 -I -B code/all12.py`（an_old/runs に固定原本、an_new/runs に新実行を置く）。
6. `python3 -I -B code/unit.py <stage> <ClaudeのDF_M05_F Iterations.csv> <WorkのIterations.csv>`。
7. 年次比較と検査は固定DFの code/analyze.py を使う。

## 正式環境で確認する場合

Workの固定手順で組んだstageに手順2を加え、Executed.txtの DF_M05_F と DF_M05_SQ の行に `SPE_M25F_DIVBRACKET=1` を足す。確認点は、2038年度の反復数、Iterations.csv の m25f_div_bracket 列、2055年度までの完走。
