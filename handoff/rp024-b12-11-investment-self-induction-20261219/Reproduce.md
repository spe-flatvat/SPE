# B12-11 再現

Python 3.12。B12-9の固定再現手順でB11-4、F1、キャッシュ、作業木、B12-8～B12-2の固定素材を準備する。B12-9固定コミット 72500ce72e7f2040d281feadce5809655da0dc7d の成果を `$W/b129`、Claude B12-10 の固定成果を `$W/b1210` に展開する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-11-investment-self-induction-20261219"
mkdir -p "$W/b1211-out"
python3 -B "$D/Static_Filter.py" --base "$W/b129" --out "$W/b1211-out"
for mode in on off; do
  set --
  if [ "$mode" = on ]; then set -- --decision-filter; fi
  python3 -B "$D/Run_Filter.py" --b129 "$W/b129" --b128 "$W/b128" --b126 "$W/b126" \
    --b125 "$W/b125" --b122 "$W/b122" --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache" \
    --trees "$W/trees" --common-income --work "$W/b1211-$mode" "$@"
done
python3 -B "$D/Analyze_Filter.py" --engine "$W/engine" --cache "$W/cache" --base "$W/b129" \
  --audit "$W/b1210" --on "$W/b1211-on" --off "$W/b1211-off" --out "$W/b1211-out"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

固定実計算があるときは静的分析と集計のみ再実行できる。Manifestは自身とSHA256SUMSを除外。SHA256SUMSはManifestを含み自身を除外。事後取得では両台帳を含め全ファイルのSHA-256とサイズを格納前原本と照合する。
