# B12-8 再現

Python 3.12。B12-6固定版の再現手順で、固定B11-4ランナー、F1、キャッシュ、作業木、B12-5およびB12-2を用意する。B12-6固定成果（コミット 6da3e3ebb48829176623df70527a0471a795ae3c）を `$W/b126` に展開する。既存系列の再計算は不要。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-8-investment-formation-20261219"
mkdir -p "$W/b128-out"
for mode in on off; do
  set --
  if [ "$mode" = on ]; then set -- --new-expansion; fi
  python3 -B "$D/Run_Investment.py" --b126 "$W/b126" --b125 "$W/b125" --b122 "$W/b122" \
    --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" \
    --common-income --work "$W/b128-$mode" "$@"
done
python3 -B "$D/Analyze_Investment.py" --engine "$W/engine" --cache "$W/cache" \
  --b126 "$W/b126" --on "$W/b128-on" --off "$W/b128-off" --out "$W/b128-out"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

B12-8 OFFは拡張信号だけを既存仕様に戻す。共通家計構造は両方ON。Manifestは自身とSHA256SUMSを除外。SHA256SUMSはManifestを含み自身を除外。固定コミットからの事後取得時は両台帳を含む全原本の実バイトSHA-256とサイズを格納前と照合する。
