# B12-4 再現手順

Python 3.12・Git。B12-3固定版の手順に従い、B11-4ランナー、F1、B11-5、B12-2、キャッシュおよび2つの固定作業木を準備する。B12-2・B12-3の再計算は不要。以下はSPE作業木のルートから実行する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-4-consumption-transmission-diagnostic-20261219"
mkdir -p "$W/b123" "$W/b124"
git archive fbcab85da8021832d53e14dbc3953d4af0cc6e96:handoff/rp024-b12-3-investment-expansion-diagnostic-20261219 |
  tar -xf - -C "$W/b123"
python3 -B "$D/Run_Consumption.py" --engine "$W/engine" --base "$W/base" --b12 "$W/b12"     --b123 "$W/b123" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" --work "$W/b124-reference"
python3 -B "$D/Extract_Cash.py" --engine "$W/engine" --base "$W/base" --b123 "$W/b123"     --cache "$W/cache" --work "$W/b124-reference" --out "$W/b124"
python3 -B "$D/Run_Consumption.py" --engine "$W/engine" --base "$W/base" --b12 "$W/b12"     --b123 "$W/b123" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" --work "$W/b124-run"     --fixed-cash "$W/b124/Fixed_Cash.csv"
python3 -B "$D/Analyze_Consumption.py" --engine "$W/engine" --base "$W/base" --b12 "$W/b12"     --b123 "$W/b123" --cache "$W/cache" --work "$W/b124-run" --out "$W/b124"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

既に検証済みの固定入力を再利用する場合、最初の二つのPython呼び出しは省略可能。固定手渡し原本から `Fixed_Cash.csv` と `Reference_Annual.csv` を出力先へ実バイトを維持して配置する。診断を実行しない検証は、固定手渡し版の全原本を取得して行う。

Manifestは自身とSHA256SUMSを除外する。SHA256SUMSはManifestを含み自身を除外する。事後取得では両台帳を含め、格納前の各原本に対して実バイトSHA-256とサイズを照合する。
