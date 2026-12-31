# Termuxで初夢版をローカル確認

GitHubからリポジトリを読めるTermuxを用意します。指定された最終修正版の固定コミットを、既存のチェックアウトから独立した一時ディレクトリに展開します。PythonはHTTP配信用です。

```sh
pkg install git python coreutils tar
printf '最終修正版の固定コミット（40桁）: '
IFS= read -r commit
repo=https://github.com/spe-flatvat/SPE.git
path=handoff/rp024-v1-final-publication-revised-20261231
stage=$(mktemp -d "${TMPDIR:-$PREFIX/tmp}/spe-rp024.XXXXXX")
git init "$stage/repo"
git -C "$stage/repo" fetch --depth=1 "$repo" "$commit"
git -C "$stage/repo" archive "$commit" "$path" | tar -xf - -C "$stage"
cd "$stage/$path"
sha256sum -c SHA256SUMS.txt
python -m http.server 8765 --bind 127.0.0.1 --directory public
```

1. Android Chromeで `http://127.0.0.1:8765/` を開き、READ・COMPARE・SIMULATEをたどります。
2. 初級で0%の初期表示と−0.5%への切替を確認します。実質GDP、実質家計可処分所得、2026〜2055年度の表、注記を確認します。詳細表を左右にスワイプし、数字が途中で改行されず、ページ全体が横にはみ出さないことを確認します。
3. 制度比較で食料品税率、N3の税率経路と外貨枯渇年、Fの計画・執行額を確認します。中級の案内には初夢版の公開対象外と表示されます。
4. 上級のNotebook取得、Colabリンク、Linux実行入口を確認します。ローカル確認は画面と導線の確認で完結します。
5. HTTPサーバーはTermuxでCtrl+Cを押して終了します。
