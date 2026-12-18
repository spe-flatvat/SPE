# B12-2 限定診断の再現

Python 3.12、Git、curl、tarを使用する。固定原本のSHA-256確認後に処理する。SPEのルートから実行する。入力はB11-5 `15845e17ac8a7af3274d75662b5246eadc05a52d`、B11-4固定ランナー `3357cf16337a575635fbfd8dbcb4204b20fb874e`、F1 `876c7e14d3b57adda141117e413edaa4f004bf22`、B12-1 `c11aa2c10d4c848e8d496a8b1faa51b9c86e468b`。B11-3 `8e3ac9bd030403e68df8d290a34cbf175df55be1` 由来の配分ロジックはB11-4固定ランナーに収録済み。ケース7の設定は固定Run.pyがB11-2から読む。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-2-zero-technology-diagnostic-20261218"
W="$(mktemp -d)"
mkdir -p "$W/engine" "$W/f1" "$W/base" "$W/audit" "$W/trees" "$W/out"
git archive 3357cf16337a575635fbfd8dbcb4204b20fb874e:handoff/rp024-b11-4-integrated-full-series-20261218 | tar -xf - -C "$W/engine"
git archive 876c7e14d3b57adda141117e413edaa4f004bf22:handoff/rp024-b11-f1-limited-fix-20261218 | tar -xf - -C "$W/f1"
git archive 15845e17ac8a7af3274d75662b5246eadc05a52d:handoff/rp024-b11-5-corrected-integration-20261218 | tar -xf - -C "$W/base"
git archive c11aa2c10d4c848e8d496a8b1faa51b9c86e468b:handoff/claude-rp024-b12-1-condition-c-diagnosis-20261218 | tar -xf - -C "$W/audit"
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
  mkdir -p "$W/trees/$pin"
  curl -fLsS "https://codeload.github.com/spe-flatvat/SPE/tar.gz/$pin" |
    tar -xz --strip-components=1 --no-same-owner -C "$W/trees/$pin"
  touch "$W/trees/$pin.ready"
done
python3 -B "$W/engine/Fetch.py" "$W/cache"
python3 -B "$D/Run_Zero.py" --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache"   --trees "$W/trees" --work "$W/run" --zero-supply-technology
cp "$D/External_Path_Trace.csv" "$W/out/"
python3 -B "$D/Analyze_Zero.py" --engine "$W/engine" --baseline "$W/base" --audit "$W/audit"   --cache "$W/cache" --work "$W/run" --out "$W/out"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

要求されたONだけを実行する。スイッチOFFはF1保持と従来の技術年率を使う静的経路。現行ランナーでは固定VAT設定の残余を生成する内部評価が行われる。提出する対象系列はBASEのSQ・F・N3の3系列。

`External_Path_Trace.csv` は今回、実行中のステージから観測した外生経路の記録。再取得する場合は、同じ実行の一時領域にある `traces/COMMON_05/C_NEGATIVE_M05/` の `common_n3.json`、`f.json`、`f/F_Runtime_Trace.json` が出揃った時点で、終了時の一時領域除去前に `python3 Capture_References.py <当該ディレクトリ> <CSV出力>` を実行する。分析では観測値と診断・固定対照それぞれの未補正労働・旧コアを照合する。

Manifestは自身とSHA256SUMSを除く。SHA256SUMSはManifestを含み自身を除く。固定コミットの事後取得では両台帳を含む全原本のサイズ・SHA-256を格納前実バイトと比較する。
