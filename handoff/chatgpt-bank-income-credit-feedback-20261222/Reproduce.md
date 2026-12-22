# 再現

固定依頼 `8e03d7a865c17574b192c482a74db531272a9f35`、固定Work `aed0751160b38b6729cdcc2b282e4a35cae2b73c`、固定Claude `954b672014f19d3817e0ce90e3557cfd19d8fbae`。固定Workの再現手順で、金融再生産を適用済みのネイティブ段と投資財価格の固定Sourcesを用意する。前回の `FR_SQ_BS` を含む固定Workの8系列の生CSVを `fixed_runs` に置く。前回の実行先を保管している場合はそのまま使用できる。

```bash
delivery=/absolute/path/to/delivery
root=/absolute/path/to/native/work
prices=/absolute/path/to/fixed/investment/Sources
fixed=/absolute/path/to/fixed/Work/Results
fixed_runs=/absolute/path/to/prior/Work/runs
out=/absolute/path/to/result
mkdir -p "$out"
for name in AgentYear NativeCredit; do
  patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/$name.patch"
done
cp "$delivery/Code/"{NativeBankIncome,bank_income}.py "$root/stages/bank_cb/"
for entry in "SQ COMMON SQ" "F COMMON F" "N3 COMMON N3" "N3 BOTH N3_BOTH"; do
  read -r policy tax label <<< "$entry"
  for condition in R1 R2; do
    bash "$delivery/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "BI_${condition}_${label}_ANCHOR" ON ON "$condition"
    bash "$delivery/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "BI_${condition}_${label}_BS" '' ON "$condition"
  done
done
bash "$delivery/Code/Run.sh" "$root" "$prices" SQ COMMON BI_OFF '' ON ''
bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH BI_REPEAT ON ON R2
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed" "$fixed_runs" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

各実行先は空にして開始する。並列は6プロセス程度に抑える。Claudeの45試験は固定Claudeの `Code/tests.py` に空の出力ディレクトリを渡して再実行できる。事後照合には固定納品Commitを個別原本のバイトを含めて空bareに取得し、`python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` を実行する。
