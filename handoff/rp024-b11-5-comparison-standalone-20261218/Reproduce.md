# B11-5 比較UI単体版

固定原本は `15845e17ac8a7af3274d75662b5246eadc05a52d` の `handoff/rp024-b11-5-corrected-integration-20261218/`。単体版HTMLをローカルで開くと、同じファイルに埋め込んだ21データファイル分の値が展開される。ブラウザにはJavaScriptとgzip展開API（DecompressionStream）が必要。データ展開に失敗した場合はページ内に表示する。

自己完結性を保つため、年次CSVのリンクは選択中の版・経路・リスクの3施策・30年分、全28表示用指標の絶対値を出力する。フル列の計算原本は固定B11-5の `Annual/` を参照する。集計CSV、来歴CSV、報告書のダウンロードは固定原本のバイト列をHTMLに格納した。

```sh
set -eu
D=/absolute/path/to/standalone
W=$(mktemp -d)
mkdir -p "$W/fixed" "$W/isolated"
git archive 15845e17ac8a7af3274d75662b5246eadc05a52d:handoff/rp024-b11-5-corrected-integration-20261218 |
  tar -xf - -C "$W/fixed"
python3 "$D/Build_Standalone.py" "$W/fixed" "$W/isolated/Comparison_Standalone.html"
cmp "$D/Comparison_Standalone.html" "$W/isolated/Comparison_Standalone.html"
python3 "$D/Check_Standalone.py" "$W/fixed" "$W" /absolute/path/to/chromium "$W/isolated/Comparison_Standalone.html"
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

HTML生成はPython標準ライブラリで行う。ブラウザ検証はPython Playwright、pandas、NumPyを使用。年次CSVは検証プログラムの比較対照としてのみ読み取り、ブラウザには単体HTMLを置いた隔離ディレクトリを開く。Manifestは両台帳を除いたファイルを記録し、SHA256SUMSは自身を除く。固定版事後取得は両台帳を含めて格納前バイトと比較する。
