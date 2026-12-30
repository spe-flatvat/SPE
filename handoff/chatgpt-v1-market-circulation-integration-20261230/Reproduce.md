# 研究版の再現

固定参照は以下のとおりです。

- 正式V1 `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1`
- 先行Work `3ced21b989e3b4c4ef9696d0be7726ad540730d2` の `handoff/chatgpt-v1-common-circulation-integration-20261229`
- SAFE `6425ecb88671aad50f273a4cdfcbd05e7c72ce49` の `handoff/chatgpt-government-finance-credit-recovery-20261230`
- Claude `979a95e870f936aeb3afc7bda0715726617519d4` の `handoff/claude-v1-stock-flow-closure-research-20261230`

Python 3.12.16 と正式パッケージの requirements.txt を使用します。例の変数はすべて絶対パスです。実行先は新規作成します。公式ランナーで依存ソース437点の照合を行います。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash "$pkg/run.sh" setup "$runtime"
bash "$delivery/code/Prepare.sh" "$pkg" "$work" "$safe" "$claude" "$runtime" "$inputs"
python -B "$delivery/code/Build_Jobs.py" "$claude/config/s6_bi.txt" "$delivery/config"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/config/Batch.txt" "$inputs" 6
python -B "$delivery/code/Compare_Market.py" "$work" "$safe" "$claude" "$runtime" "$delivery"
python -B "$delivery/code/Build_Report.py" "$delivery"
node "$delivery/code/Check_Chart.cjs" "$delivery/Comparison.html"
```

`JOIN30` は2055年度まで、他の研究ケースは2075年度までです。両期間とも2026年度は固定基準年です。短縮起動試験の終了年は2027年度でした。本計算は先行Work固定版の輸出入力を優先します。

`Raw_Index.csv` のパスは実行先ルートからの相対パスです。生CSVは実行先の `runs/X_MC_*/` にあります。作業領域の自動整理で保持されなくなる可能性があります。生CSVの固定保全は後続工程です。
