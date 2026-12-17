# B11-4 再現・保全照合

Python 3.12、curl、tar、Gitコミット固定原本。既存B11-2/3の再計算は不要。固定作業木2件と原本キャッシュがあればそのまま利用できる。全出力は新規一時領域に生成する。

```bash
set -euo pipefail
D="$(pwd)"
W="$(mktemp -d)"
B10="https://raw.githubusercontent.com/spe-flatvat/SPE/e841d10f4fe7cec66b3bd996be29101a9c3ab445/handoff/rp024-b10-5-integrated-full-series-20261216"
mkdir -p "$W/ui" "$W/output"
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
  mkdir -p "$W/trees/$pin"
  curl -fLsS "https://codeload.github.com/spe-flatvat/SPE/tar.gz/$pin" |
    tar -xz --strip-components=1 --no-same-owner -C "$W/trees/$pin"
  touch "$W/trees/$pin.ready"
done
for file in Comparison.html Annual_A_NEGATIVE_M05_ON.csv Annual_C_NEGATIVE_M05_ON.csv Annual_C_BASE_1PCT_ON.csv; do
  curl -fLsS "$B10/$file" -o "$W/ui/$file"
done
python -B "$D/Run.py" --cache "$W/cache" --trees "$W/trees" --work "$W/run" --workers 4
python -B "$D/Analyze.py" --cache "$W/cache" --work "$W/run" --out "$W/native"
python -B "$D/Integrate.py" --cache "$W/cache" --work "$W/run" --native "$W/native" --out "$W/output" --ui "$W/ui"
python -B "$D/UI.py" --out "$W/output" --template "$W/ui/Comparison.html"
python -B "$D/Check_UI.py" --out "$W/output" --chromium /path/to/chromium
```

実ブラウザ確認にはPlaywrightと実行可能なChromium系バイナリを使用。静的UIの利用は同じフォルダに固定データを置いて Comparison.html を開く。表示対象の未計算値は空欄へ推計補完しない。配分台帳は更新優先方式の資源競合を記録し、一律納入の投資・資金は Investment 台帳を使う。平時の復旧ゼロは年次台帳に収録。固定版の限定系列に項目がないときはN/A。年次差の累積は表示上の集計であり経済モデルの実行ではない。

Run.py の内部VAT残余生成と危機解探索の反復は系列件数に含めない。Jobs.json は実行ジョブと危機の対応。Provenance.csv は固定版の再利用・新規・代表再現および未収束。既存の独立検算は固定証跡として再利用。

両台帳のうち Manifest.csv は自分とSHA256SUMS.txtを除く個別原本を収録し、SHA256SUMS.txt は自分を除いてManifestを含める。ローカルで `sha256sum -c SHA256SUMS.txt`、固定版の取得後に `python -B Verify_Fixed.py --pin <成果コミット> --local .` で照合。
