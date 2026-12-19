# B12-9 再現

Python 3.12。B12-8固定版の再現手順でB11-4ランナー、F1、キャッシュ、作業木、B12-6・B12-5・B12-2を準備。B12-8固定コミット 025521d3fd21630717533081f995aac663acce4b の成果ディレクトリを `$W/b128` に展開する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-9-maintenance-persistent-demand-20261219"
mkdir -p "$W/b129-out"
for mode in on off; do
  set --
  if [ "$mode" = on ]; then set -- --maintenance --persistent-demand; fi
  python3 -B "$D/Run_Maintenance.py" --b128 "$W/b128" --b126 "$W/b126" --b125 "$W/b125" --b122 "$W/b122" \
    --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" \
    --common-income --work "$W/b129-$mode" "$@"
done
python3 -B "$D/Analyze_Maintenance.py" --engine "$W/engine" --cache "$W/cache" \
  --b128 "$W/b128" --on "$W/b129-on" --off "$W/b129-off" --out "$W/b129-out"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

静的台帳のみの再生成はON/OFF作業先に存在しないディレクトリを指定して分析コマンドだけを実行する。既存計算がある場合は分析のみ再実行できる。Manifestは自身とSHA256SUMSを除外。SHA256SUMSはManifestを含み自身を除外。事後取得では両台帳を含む全原本の実バイトSHA-256とサイズを照合する。
