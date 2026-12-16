# B10-5 再現

Python 3.12、Gitおよび固定SPEリポジトリを使用する。固定入力は `Fixed_Inputs.json` を参照する。B10-4のON／OFFネイティブ出力を保持している場合、代表9系列の再実行を省略できる。

```sh
D=handoff/rp024-b10-5-integrated-full-series-20261216
B9=handoff/rp024-b9-integrated-full-series-20261216
B104=handoff/rp024-b10-4-fiscal-crisis-resilience-20261216
W=/tmp/spe-b105
mkdir -p "$W/representative" "$W/runs" "$W/result"
for mode in OFF ON; do
  python3 -B "$B104/Run.py" --repo . --scratch "$W/cache" \
    --out "$W/representative/$mode" --mode "$mode" > "$W/representative/$mode.log" 2>&1 || exit 1
done
for route in A_NEGATIVE_M05 C_NEGATIVE_M05 C_BASE_1PCT; do
  for mode in OFF ON; do
    python3 -B "$D/Run.py" --repo . --scratch "$W/cache" --path "$route" --mode "$mode" \
      --out "$W/runs/${route}_$mode" > "$W/runs/${route}_$mode.log" 2>&1 || exit 1
  done
  python3 -B "$D/Run.py" --repo . --scratch "$W/cache" --path "$route" --mode OFF --vat-off \
    --out "$W/runs/${route}_VAT" > "$W/runs/${route}_VAT.log" 2>&1 || exit 1
done
python3 -B "$D/Build.py" --runs "$W/runs" --representative "$W/representative" \
  --b9 "$B9" --b104 "$B104" --output "$W/result"
python3 -B "$D/Extras.py" --runs "$W/runs" --representative "$W/representative" \
  --b104 "$B104" --older handoff --output "$W/result"
python3 -B "$D/UI.py" --b9 "$B9" --output "$W/result"
python3 -B "$D/Check_Data.py" --output "$W/result"
python3 -B "$D/Check_UI.py" --output "$W/result"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

ネイティブ出力先は未作成のディレクトリを指定する。入力バイトから計算したキャッシュ識別子が一致する実計算キャッシュは再開に使える。F VAT_OFF診断は主計算から独立しており、比較はF平時だけを抽出する。UIは `Comparison.html` と同じ階層の `Data_*.js` をローカルで開く。CSVは個別に参照できる。データと操作ロジックの検証にはNode.jsを使用した。390px実ブラウザ検証用の Check_UI.py にはPython Playwrightと起動可能なChromiumが必要。

Manifestは両台帳を除く個別原本のサイズとSHA-256を収録する。SHA256SUMSはManifestを含め、自身を除く。固定取得したリポジトリを `Verify.py --repo /path/to/clone --pin <成果Commit>` に渡すと、両台帳を含む全原本を照合できる。
