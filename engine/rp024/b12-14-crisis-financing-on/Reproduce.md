# B12-14 再現

Python 3.12、Git、Playwright、Chromium headless shell を使用する。B12-12固定版（2812582f56f0e9e2cf564cf3c00732934c14c6db）の Reproduce.md に従って固定エンジン、キャッシュ、作業木とB12-11素材を準備する。B12-12固定成果を `$W/b1212`、Claude B12-13固定成果を `$W/claude-b1213` に個別原本として展開する。固定ファイルは Source_Receipts.csv を参照する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-14-crisis-financing-integration-20261219"
mkdir -p "$W/b1214-out"
python3 -B "$D/Run_Financing.py" --b1212 "$W/b1212" --engine "$W/engine" \
    --cache "$W/cache" --trees "$W/trees" --fixed "$W/b1211" --work "$W/b1214-run"
python3 -B "$D/Analyze_Financing.py" --engine "$W/engine" --cache "$W/cache" \
    --work "$W/b1214-run" --base "$W/b1212" --audit "$W/claude-b1213" --out "$W/b1214-out"
cp "$D/Report.md" "$D/Source_Receipts.csv" "$W/b1214-out/"
python3 -B "$D/Build_UI.py" --fixed "$W/b1212" --out "$W/b1214-out"
python3 -B "$D/Check_UI.py" --out "$W/b1214-out" --chromium /path/to/chromium-headless-shell
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

回収した実行原本が揃う場合は分析コマンドから再開できる。Execution.log の時間は実行環境に依存する。Manifest.csv は自身と SHA256SUMS.txt を除いた成果物のサイズとSHA-256を記録する。SHA256SUMS.txt は Manifest.csv を含めて自身を除く。
