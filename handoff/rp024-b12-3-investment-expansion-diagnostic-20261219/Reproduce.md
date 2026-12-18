# B12-3 限定実行の再現

Python 3.12、Git、curl、tar。B12-2固定コミット `ef855fcae946fccc6d05c3088dc26a946d0b19d4` の再現手順にある固定入力の展開、キャッシュと2つの固定作業木の準備までを行う。B12-2のネイティブ計算の再実行は不要。下記ではその時点の `$W/engine`、`$W/f1`、`$W/base`、`$W/cache`、`$W/trees` を利用する。

```sh
set -eu
D="$(pwd)/handoff/rp024-b12-3-investment-expansion-diagnostic-20261219"
mkdir -p "$W/b12" "$W/b123-result"
git archive ef855fcae946fccc6d05c3088dc26a946d0b19d4:handoff/rp024-b12-2-zero-technology-diagnostic-20261218 |
  tar -xf - -C "$W/b12"
python3 -B "$D/Run_Expansion.py" --engine "$W/engine" --base "$W/base" --b12 "$W/b12" \
    --f1 "$W/f1" --cache "$W/cache" --trees "$W/trees" --work "$W/b123-run"
python3 -B "$D/Analyze_Expansion.py" --engine "$W/engine" --base "$W/base" --b12 "$W/b12" \
    --cache "$W/cache" --work "$W/b123-run" --out "$W/b123-result"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

対照Eは固定B11-5投資台帳をキー付きで読み、元の希望式と照合する。生成した年次Eを隔離Growth.pyに埋め込む。N3の補正前外生値は集計後の別トレースに依存せず、ネイティブ年次原本に記録する。実計算原本は対象N3行とスコープを保持する。内部評価件数はネイティブ検証ファイルと実行ログを参照。

Manifestは自身とSHA256SUMSを除き、SHA256SUMSはManifestを含めて自身を除く。固定コミット事後取得では双方を含む全原本のサイズ・実バイトSHA-256を格納前と照合する。
