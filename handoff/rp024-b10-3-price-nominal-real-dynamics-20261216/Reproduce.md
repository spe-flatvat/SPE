# B10-3 再現手順

Python 3.12とGitを使用する。SPEのルートで固定Commitを取得する。参照先は `Fixed_Inputs.json` と `Native_Dependencies.json` に記録した。

```sh
D=handoff/rp024-b10-3-price-nominal-real-dynamics-20261216
W=/tmp/spe-b103
mkdir -p "$W" "$W/results"
for mode in ON OFF P0 P1 P3 NOREAL; do
  python -B "$D/Run.py" --repo . --scratch "$W/cache" \
    --out "$W/b103-native-$mode" --mode "$mode" > "$W/$mode.log" 2>&1
done
python -B "$D/Check_Price.py"
python -B "$D/Build.py" --repo . --native "$W" --out "$W/results"
```

各ネイティブ出力ディレクトリは未作成のパスを使う。ONは2%参照の主計算、OFFはB10-2再現。P0・P1・P3はC／−0.5%平時・複合の参照率だけを0%・1%・3%に変更。NOREALはC／−0.5%平時・2%参照で、新規の賃金・投資資金枠の価格から実質への二経路を停止する。複合条件の参照2%値はONから抽出する。旧ランナー内部のVAT_OFFは主計算件数から除いた。

`Manifest.csv` は原本のSHA-256とサイズを収録。`SHA256SUMS.txt` は各原本とManifestを対象とする。Manifestは両台帳を対象外とし、SHA256SUMSは自己参照を除外する。GitHub保全確認では両台帳を含めて固定Commitから再取得し、元のファイルと照合する。

```sh
cd "$D"
sha256sum -c SHA256SUMS.txt
python -B Verify.py --repo /path/to/retrieved/repo --pin <成果Commit> --local .
```
