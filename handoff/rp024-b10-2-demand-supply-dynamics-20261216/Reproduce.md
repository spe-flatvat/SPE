# B10-2 再現手順

SPEのルートで、固定依存を含むGit作業領域とPython 3.12で実行する。実行基準は `Fixed_Inputs.json` と `Native_Dependencies.json` の固定Commit。下の `--out` で指定するネイティブ出力ディレクトリは未作成のパスを用いる。

```sh
D=handoff/rp024-b10-2-demand-supply-dynamics-20261216
W=/tmp/spe-b102
mkdir -p "$W" "$W/results"
for mode in ON OFF NO_WEAKNESS NO_EXPANSION; do
  python -B "$D/Run.py" --repo . --scratch "$W/cache" \
    --out "$W/b102-native-$mode" --mode "$mode" > "$W/$mode.log" 2>&1
done
python -B "$D/Check_Dynamics.py"
python -B "$D/Build.py" --repo . --native "$W" --out "$W/results"
```

ON/OFFはそれぞれ主計算270年次。NO_WEAKNESSとNO_EXPANSIONはそれぞれC／−0.5%平時90年次で、変更対象の経路を外して所得・価格・投資・財政を含めてネイティブに再計算する。OFFはB10-1モデルであり、既存ランナー内部のVAT_OFF分岐は主計算件数に含めない。再実行の設定・モードは `Growth.py` と `Settings.json` にある。

`Manifest.csv` は原本の実バイトSHA-256とサイズ、`SHA256SUMS.txt` は原本とManifestの実バイトSHA-256を記録する。Manifestには自己参照防止のため両台帳を載せない。保全照合では両台帳も固定Commitから取得し、作業原本と比較する。

```sh
cd "$D"
sha256sum -c SHA256SUMS.txt
python -B Verify.py --repo /path/to/retrieved/repo --pin <成果Commit> --local .
```
