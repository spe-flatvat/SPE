# B11 F1限定修正の再現

Python 3.12、Git、curl、tar。固定B11-4の比較対照を再利用する。B11-4の再現手順で準備したキャッシュと2つの固定作業木を使用できる。新規出力ディレクトリを指定する。ネイティブランナーは1ジョブずつ実行する。

- 依頼 `a677b11a15b614657370b1fc644fb535cc881761`
- 原因解析 `7d3ff905d08bf3d4d4d97d742b25802bc0a3558f`
- B11-4 `3357cf16337a575635fbfd8dbcb4204b20fb874e`
- Claude B11 `fd12536c2b0c62aec205c057358f58bfeb3e8e67`
- B10-5 `e841d10f4fe7cec66b3bd996be29101a9c3ab445`
- Growth.py原本の固定元B10-3 `2d4a70abcfcff916b1980c7176d4e1358d06f061`

```sh
D="$(pwd)/handoff/rp024-b11-f1-limited-fix-20261218"
W="$(mktemp -d)"
mkdir -p "$W/engine" "$W/diagnosis" "$W/result" "$W/trees"
B11=3357cf16337a575635fbfd8dbcb4204b20fb874e
git archive "$B11:handoff/rp024-b11-4-integrated-full-series-20261218" | tar -xf - -C "$W/engine"
git archive 7d3ff905d08bf3d4d4d97d742b25802bc0a3558f:handoff/rp024-b11-f1-f3-causal-diagnosis-20261218 | tar -xf - -C "$W/diagnosis"
for pin in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
  mkdir -p "$W/trees/$pin"
  curl -fLsS "https://codeload.github.com/spe-flatvat/SPE/tar.gz/$pin" |
    tar -xz --strip-components=1 --no-same-owner -C "$W/trees/$pin"
  touch "$W/trees/$pin.ready"
done
python3 -B "$W/engine/Fetch.py" "$W/cache"
python3 -B "$D/Run_F1.py" --engine "$W/engine" --cache "$W/cache" --trees "$W/trees" --work "$W/run"
python3 -B "$D/Compare.py" --engine "$W/engine" --work "$W/run" --cache "$W/cache" \
    --fixed "$W/engine" --diagnosis "$W/diagnosis" --out "$W/result"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

Native_Annualは対象N3行の全列を元の数値文字列で格納。付随する投資、財政、配分、復旧台帳は固定B11-4のAnalyzerを流用した対象行の出力。平時は復旧年N/A。危機で回復年が空欄の場合は2055年までの条件未達。両台帳のうちManifestは両台帳を除き、SHA256SUMSは自身を除く。事後取得では両台帳を含めて元の保存バイト列と照合する。
