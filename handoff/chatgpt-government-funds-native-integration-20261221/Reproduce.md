# 再現

固定Work `8f13f9df15696fae5a1f90ae2dd3759dfcf1ea36` の再現手順で、投資財価格まで適用済みの `stages/bank_cb`、法人・個人税および固定起動ルートを別作業域に組み立てる。前回の4系列の生出力は回帰照合に使用する。固定Claude `d05ef9f96bfe3e297a4d3ff5fdee08ee2232e35b` の納品で `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py` を実行する。

```bash
delivery=/absolute/path/to/this/delivery
root=/absolute/path/to/native/work
fixed=/absolute/path/to/fixed/investment/delivery
prior_runs=/absolute/path/to/fixed/investment/runs
out=/absolute/path/to/new/results

patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/"{NativeGovernmentFunds,gov_funds}.py "$root/stages/bank_cb/"
mkdir -p "$out"
python -B "$delivery/Code/Observe.py" "$delivery/Inputs" "$out/Observed_Stocks_and_Flows.csv"
for policy in SQ F N3; do
  bash "$delivery/Code/Run.sh" "$root" "$fixed/Sources" "$policy" COMMON "${policy}_GOV"
done
bash "$delivery/Code/Run.sh" "$root" "$fixed/Sources" N3 BOTH N3_BOTH_GOV
bash "$delivery/Code/Run.sh" "$root" "$fixed/Sources" N3 BOTH N3_BOTH_REPEAT
bash "$delivery/Code/Run.sh" "$root" "$fixed/Sources" SQ COMMON SQ_OFF ''
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed/Results" "$prior_runs" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

2026年はアンカーであり、新規スコープのキャッシュ・資金差の比較は2027年から。空bareでの事後取得後に `Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で原本集合・サイズ・SHA-256を確認する。前回の実行環境に同名の出力がある場合は新しい作業ルートを使う。
