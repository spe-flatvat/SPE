# 実計算原本の読み方

`native/` と `chromium/` はFのT30代表条件の生CSV各104件です。Chromiumの連続再実行、先行Worker、Linux WebKitの生CSVはすべて `chromium/` の対応ファイルと同じバイト列でした。3件の実行ごとの原本ハッシュは `repeat/`、`legacy/`、`webkit/` の `Raw_SHA256SUMS.txt` を参照してください。

`chromium-comparison/` と `webkit-comparison/` はネイティブとの照合、`repeat-comparison/` と `worker-comparison/` はChromium同士の照合です。後者2件の表にある `native` 列は左側の比較元を意味します。
