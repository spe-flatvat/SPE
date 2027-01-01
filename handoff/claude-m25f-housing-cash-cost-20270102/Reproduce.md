# M-25f補完（i042）Reproduce

## 前提

- 正式v7.0の実行一式（d8ccf8cd、handoff/chatgpt-v7-final-execution-20261231/）とM24の実行器。手順はi039補完（c77d209）のReproduce.mdと同じ。
- python -I -B、OMP_NUM_THREADS=1、2並列。1ケース約75〜280秒。

## 手順

1. code/build.sh で stage を作る（apply_m25b〜m25g の後に apply_m25h.py。apply_m25h.py と M25H.py は同じフォルダに置く）。差分は code/stage_i042.diff。
2. stageを入れ替えて settings/jobs_M.txt（DW）、jobs_D.txt（DF −0.5%、DX）、jobs_E.txt（DF 0%）、jobs_G.txt（OFF回帰）を実行し、終了後に正式stageへ戻す。
3. `python3 -I -B code/analyze.py <Checks.pyのフォルダ> <runs> <出力>`。runsには今回の30実行と、Raw_Reuse.csvのSP原本12実行を `X_<名前>` で置く。
4. `python3 -I -B code/tables.py <出力> Comparison.md`
5. `python3 -I -B code/regress.py <回帰のruns> <SP原本> <HS原本> results/OFF_Regression.csv`

## 原本

- raw/：今回の30実行の全CSV。
- results/Annual.csv：比較に使った年次値（固定対照を含む）。
- OFF回帰5実行は固定原本と一致したので再格納していない。
- Manifest.csv：今回の全ファイルのサイズとSHA-256。
