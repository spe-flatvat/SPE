# B12-6 限定実行の再現

B12-5固定版の再現手順でB11-4ランナー、F1、固定キャッシュ、作業木を準備する。B12-5固定成果を `$W/b125`、B12-2固定成果を `$W/b122` に、それぞれgit archiveから展開する。固定コミットは Source_Receipts.csv を参照。Python 3.12。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-6-demand-cycle-diagnosis-20261219"
mkdir -p "$W/b126-out"
for mode in off on; do
  set --
  if [ "$mode" = on ]; then set -- --common-income; fi
  python3 -B "$D/Run_Cycle.py" --b125 "$W/b125" --b122 "$W/b122" \
    --engine "$W/engine" --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" \
    --work "$W/b126-$mode" "$@"
done
python3 -B "$D/Analyze_Cycle.py" --engine "$W/engine" --cache "$W/cache" \
  --b125 "$W/b125" --b122 "$W/b122" --on "$W/b126-on" --off "$W/b126-off" --out "$W/b126-out"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

計算が完了済みの作業木では分析だけを再実行できる。Manifestは自身とSHA256SUMSを除く。SHA256SUMSにはManifestを含み自身を除く。固定Commitからの事後取得時は両台帳を含む全原本のサイズ・SHA-256を格納前と照合する。
