# B11-5 再現と保全照合

Python 3.12標準ライブラリで統合する。ブラウザ検証にはPython Playwright、pandas、NumPy、Chromiumを使用する。次の固定Gitオブジェクトを保持するリポジトリのルートで実行する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b11-5-corrected-integration-20261218"
W="$(mktemp -d)"
mkdir -p "$W/base" "$W/fix" "$W/b10" "$W/out"
git archive 3357cf16337a575635fbfd8dbcb4204b20fb874e:handoff/rp024-b11-4-integrated-full-series-20261218 | tar -xf - -C "$W/base"
git archive 876c7e14d3b57adda141117e413edaa4f004bf22:handoff/rp024-b11-f1-limited-fix-20261218 | tar -xf - -C "$W/fix"
git archive e841d10f4fe7cec66b3bd996be29101a9c3ab445:handoff/rp024-b10-5-integrated-full-series-20261216 | tar -xf - -C "$W/b10"
python3 -B "$D/Build.py" --base "$W/base" --fix "$W/fix" --b10 "$W/b10" --out "$W/out"
python3 -B "$D/Check_Integration.py" --out "$W/out" --base "$W/base" --fix "$W/fix"
cp "$D/Report.md" "$W/out/"
python3 -B "$D/Check_Browser.py" "$W/out" "$W/out" /absolute/path/to/chromium
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

`Build.py` は入力サイズ・SHA-256を固定台帳と照合し、固定B11-4のAnalyzeの年次変換とIntegrateの集計、UI生成処理を実行する。F1修正版ネイティブ計算の再現が別途必要な場合は、固定 `876c7e14d3b57adda141117e413edaa4f004bf22` の `Run_F1.py` と `Reproduce.md` を一緒に使う。通常の統合ではF1を含む既計算原本を使用し、ネイティブ計算を呼び出さない。

HTMLは同じ階層に `Data_*.js` を置いてローカルで開く。表の元CSVは `Annual/` にある。`Annual_Source/` は比較・累積を付与する前のB11-5年次原本。空欄の扱いは元版の定義を継承する。報告書、統合検証の集計、ブラウザログなどは実行・検証の証拠で、ブラウザ版や環境記述は再実行時に変わり得る。

`Manifest.csv` は自身と `SHA256SUMS.txt` を除く個別原本のサイズ・SHA-256を記録する。`SHA256SUMS.txt` は自身を除きManifestを含む。固定コミットの事後取得では両台帳を含む全原本を格納前の実バイトと照合する。
