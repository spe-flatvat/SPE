# Android Chromeでの確認

1. 固定コミットの納品ディレクトリから Comparison.html を個別保存する。GitHubのファイル表示画面では「Download raw file」を使う。Termuxにアクセス可能な場所へ保存する。
2. Termuxで対象ディレクトリに移動し、次を実行する。初回だけ `pkg install python` が必要。共有ダウンロード領域を使う場合は、Termuxで一度 `termux-setup-storage` を実行して許可を付け、`cd ~/storage/downloads` で移動する。

```sh
sha256sum Comparison.html
python -m http.server 8765 --bind 127.0.0.1
```

3. Chromeで [http://127.0.0.1:8765/Comparison.html](http://127.0.0.1:8765/Comparison.html) を開く。ローカル表示中はTermuxを起動したままにする。確認後はTermuxで Ctrl+C。
4. 初期表示の平穏・成長0%で4世代の3グラフを確認する。複合・−0.5%・Fに切り替え、政府債務と消費者物価を別々のグラフで選ぶ。
5. 生産資本を選び、正式v7.0が欠損と理由付きで表示されることを確認する。CPI共通と旧公表定義を切り替え、所得・消費の指標ラベルを確認する。

HTML単体で動作する。ネットワークは初回取得とTermuxへのPython導入時にのみ必要。

Comparison.html の期待SHA-256は `e9509650bc75f36219a95af652a5ea453392b4d971ca027ab00e4c12a298288c`。
