# 再現

固定Work `0e3eef3f5aa4c081910b5358142d1a57bf60195d` の手順で、政府資金・期首BS・UNID追跡まで含む固定実行パスを別の作業ルートに構成する。固定投資財価格は `8f13f9df15696fae5a1f90ae2dd3759dfcf1ea36` のSources。前回4系列の実行結果を比較に再利用。Claude配布のルートで `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py` を実行する。

```bash
delivery=/absolute/path/to/this/delivery
root=/absolute/path/to/native/work
fixed=/absolute/path/to/fixed/opening-bs/delivery
prices=/absolute/path/to/fixed/investment/delivery/Sources
prior_runs=/absolute/path/to/opening-bs/runs
out=/absolute/path/to/new/results
mkdir -p "$out"
for f in AgentYear CashBridge; do
  patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/$f.patch"
done
cp "$delivery/Code/"{NativeAnchorTransfer,gov_transfer}.py "$root/stages/bank_cb/"
python -B "$delivery/Code/Verify_Source_Cells.py" "$delivery/Inputs"
python -B "$delivery/Code/Test_Native_Anchor.py" "$root/stages/bank_cb"
for p in SQ F N3; do
  bash "$delivery/Code/Run.sh" "$root" "$prices" "$p" COMMON "${p}_ANCHOR"
done
bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH N3_BOTH_ANCHOR
bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH N3_BOTH_REPEAT
bash "$delivery/Code/Run.sh" "$root" "$prices" SQ COMMON SQ_OFF ''
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed/Results" "$prior_runs" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

原本検証は空bareで固定納品Commitを事後取得し、`Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で実施する。実行の仕組みと根拠境界はInterface.mdを参照。
