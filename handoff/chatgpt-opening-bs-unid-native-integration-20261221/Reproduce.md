# 再現

固定Work `a070812d67191a3189400c94d80c5fdb9d42280e` の手順で、政府資金循環付きのネイティブステージを別作業ルートに構成する。投資財価格入力は固定 `8f13f9df15696fae5a1f90ae2dd3759dfcf1ea36` のSources。前回4系列の生出力を回帰照合に用いる。依存原本の系譜は固定Workの手順を参照する。

```bash
delivery=/absolute/path/to/this/delivery
root=/absolute/path/to/native/work
fixed=/absolute/path/to/government-funds-delivery
price=/absolute/path/to/fixed-investment-delivery/Sources
prior_runs=/absolute/path/to/government-funds-runs
out=/absolute/path/to/new/results
mkdir -p "$out"
patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/"{NativeOpeningAudit,opening_bs}.py "$root/stages/bank_cb/"
for p in SQ F N3; do
  bash "$delivery/Code/Run.sh" "$root" "$price" "$p" COMMON "${p}_BS"
done
bash "$delivery/Code/Run.sh" "$root" "$price" N3 BOTH N3_BOTH_BS
bash "$delivery/Code/Run.sh" "$root" "$price" N3 BOTH N3_BOTH_REPEAT
bash "$delivery/Code/Run.sh" "$root" "$price" SQ COMMON SQ_OFF ''
python -B "$delivery/Code/Observe.py" "$delivery/Inputs" "$out/Observed_Opening_Cells.csv"
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed/Results" "$prior_runs" "$out"
python -B "$delivery/Code/Anchor_Trace.py" "$root/runs" "$out"
python -B "$delivery/Code/Test_Native.py" "$out/Opening_BS.csv"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

固定Claude納品のルートで `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py` を実行する。既存の実行パス設定は固定Workの手順に従う。空bareでの事後取得後、`Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で集合・サイズ・実バイトSHA-256を照合する。
