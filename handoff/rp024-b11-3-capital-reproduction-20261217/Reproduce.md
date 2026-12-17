# B11-3 再現

Python 3.12、curl、tar。固定B11-2実行基盤と同じ固定作業木2件を、利用者のリポジトリ外の一時領域に展開する。

```bash
set -euo pipefail
D="$(pwd)"
W="$(mktemp -d)"
chmod u+x "$D/git"
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
  mkdir -p "$W/trees/$pin"
  curl -fLsS "https://codeload.github.com/spe-flatvat/SPE/tar.gz/$pin" |
    tar -xz --strip-components=1 --no-same-owner -C "$W/trees/$pin"
  touch "$W/trees/$pin.ready"
done
python -B "$D/Run.py" --cache "$W/cache" --trees "$W/trees" --work "$W/run" --workers 4
python -B "$D/Analyze.py" --cache "$W/cache" --work "$W/run" --out "$W/analysis"
sha256sum -c SHA256SUMS.txt
```

固定作業木を準備済みの場合は、その場所を `--trees` で指定する。別作業領域でB10固定ソースを展開し、B11-2のケース7パラメータを原数値で適用する。OFFはB11-2と同じコード経路。改善候補では `Allocation.py` を一時Growth.pyへ追加する。F VAT残余の内部パイロットは系列件数に含めない。結果を履歴に混ぜないため、失敗からの再試行は別の `--work` ディレクトリで行える。

`Annual/` は比較・年次価格・家計・GDP・拘束、`Investment/` は資本・資金・投資の橋渡し、`Allocation/` は識別可能部分の納入・消費減少・保護復旧・残余、`Fiscal/` は四部門、`Recovery/` は危機の物的・財政・施工、`Decomposition.csv` は年次減耗比とGDP差の分解。消費と投資の配分後系列は、現行マクロ需要代理を配分前列として残し、同じ振替額で増減した。フルSNA支出恒等式は未識別。価格と資源所得は既存ランナーの内生値。

`Manifest.csv` は両台帳以外の個別原本のサイズとSHA-256を収録する。`SHA256SUMS.txt` はManifestを含み、自分自身を除く。固定版からの原本照合には `Verify_Fixed.py --pin <成果コミット> --local <原本ディレクトリ>` を使用する。
