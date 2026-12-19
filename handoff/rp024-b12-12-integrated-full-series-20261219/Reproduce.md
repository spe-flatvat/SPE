# B12-12 再現

Python 3.12、Git、PlaywrightとChromium。固定B12-11の手順でB11-4ランナー、キャッシュ、固定作業木を準備する。B12-11固定原本を `$W/b1211`、B11-5修正版を `$W/b115`、B11-5単体HTML原本を `$W/standalone` に展開する。入力の固定情報は Source_Receipts.csv を参照。既存診断の再実行は不要。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-12-integrated-full-series-20261219"
mkdir -p "$W/b1212-out"
python3 -B "$D/Run_Full.py" --engine "$W/engine" --cache "$W/cache" --trees "$W/trees" \
    --fixed "$W/b1211" --work "$W/b1212-run"
python3 -B "$D/Analyze_Full.py" --engine "$W/engine" --cache "$W/cache" --work "$W/b1212-run" \
    --base "$W/b115" --out "$W/b1212-out"
cp "$D/Report.md" "$W/b1212-out/Report.md"
python3 -B "$D/Build_UI.py" --fixed "$W/standalone" --out "$W/b1212-out"
python3 -B "$D/Check_UI.py" --out "$W/b1212-out" --chromium /path/to/chromium-headless-shell
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

ネイティブ出力が完成した経路は固定ランナーが再利用する。分析以降はネイティブ計算を呼び出さない。Reportは現行引渡し版を埋め込む。Manifestは自分自身とSHA256SUMSを除外し、SHA256SUMSはManifestを含み自身を除外する。格納後は両台帳を含む全原本の実バイトSHA-256とサイズを別領域で格納前と照合する。
