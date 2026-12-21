# 再現手順

固定依頼 `d7715cce5fd02cfc2112fc2f0f0e2540bf82f887`。Work `5d07428a4c87a86ed39695a601a298d1fb7f7eda` の `handoff/chatgpt-anchor-transfer-native-integration-20261221/Reproduce.md` に沿って、処理済みS3aのステージを構築する。固定投資財価格は同手順指定の `8f13f9df15696fae5a1f90ae2dd3759dfcf1ea36`。Claude `c9076f28a6e20555a2c06a35473629e86409e324` から `handoff/claude-social-benefits-nonmarket-government-capital-20261221` を取得し、同ディレクトリで `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py /path/to/Claude_Tests.csv` を実行する。既存43系列の再実行は不要。比較にWork固定のResultsを入力する。

```bash
delivery=/absolute/path/to/delivery
root=/absolute/path/to/native/work
fixed=/absolute/path/to/fixed/anchor/delivery
prices=/absolute/path/to/fixed/investment/delivery/Sources
out=/absolute/path/to/results
mkdir -p "$out"
patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/CashBridge.patch"
cp "$delivery/Code/"{NativeGovernmentCapital,gov_social}.py "$root/stages/bank_cb/"
python -B "$delivery/Code/Test_Native.py" "$root/stages/bank_cb"
for b in C12 C123; do
    for p in SQ F N3; do
        bash "$delivery/Code/Run.sh" "$root" "$prices" "$p" COMMON "${p}_${b}" "$b"
    done
    bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH "N3_BOTH_${b}" "$b"
done
bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH N3_BOTH_REPEAT C123
bash "$delivery/Code/Run.sh" "$root" "$prices" SQ COMMON SQ_OFF_FIXED ''
bash "$fixed/Code/Run.sh" "$root" "$prices" SQ COMMON SQ_BS_OFF ''
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed/Results" "$out"
python -B "$delivery/Code/Prior_Cap.py" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
python -B "$delivery/Code/Test_Browser.py" "$out/Comparison_Standalone.html"
```

`SQ_OFF_FIXED` は追加統合を切ったS3a、`SQ_BS_OFF` はS3aも切った期首BS固定対照。これら2系列を既存SQの発行枠・引受けの原因分析用に再実行した。末尾のブラウザ検証はChromiumの実行バイナリがある環境で実行する。年次CSVの数値は実行原本、HTMLの表示丸めは最大6桁、埋込CSV照合は絶対・相対許容差とも1e−12。

固定納品を空bareから取得し、`python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` でファイル集合、バイト数、実バイトSHA-256を突き合わせる。マニフェストは自身とSHA256SUMS.txtを除外し、SHA256SUMS.txtは自身のみ除外する。
