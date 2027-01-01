# M-25f補完（i039）Reproduce

## 前提

- 正式v7.0の実行一式（d8ccf8cd、handoff/chatgpt-v7-final-execution-20261231/）とM24の実行器。手順はM-25f（0e8087c2）と住宅補完（246be8c8）のReproduce.mdと同じ。
- python -I -B、OMP_NUM_THREADS=1、2並列。1ケース約75〜150秒。

## 手順

1. 住宅補完の code/build.sh で stage を作る（apply_m25b〜m25f）。
2. `python3 code/apply_m25g.py <stage>`（M25G.pyを同じフォルダに置く）。差分は code/stage_i039.diff。
3. stageを入れ替えて settings/jobs_P.txt（SEPARATE）、jobs_D.txt（分離感度）、jobs_G.txt（OFF回帰）を実行し、終了後に正式stageへ戻す。
4. `python3 code/analyze.py <Checks.pyのフォルダ> <runs> <出力>`。runsには今回の24実行と、Raw_Reuse.csvのHS・CAL原本24実行を `X_<名前>` で置く。
5. `python3 code/tables.py <出力> Comparison.md`

## 原本

- raw/：今回の24実行の全CSV。
- results/Annual.csv：比較に使った年次値（固定対照を含む）。
- OFF回帰5実行は固定原本と一致したので再格納していない。
- Manifest.csv：今回の全ファイルのサイズとSHA-256。
