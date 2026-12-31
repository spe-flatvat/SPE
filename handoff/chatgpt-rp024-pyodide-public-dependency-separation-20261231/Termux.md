# Termuxで固定年次プレビューを確認する

前提はGitHub読取アクセスとTermuxのGit・Python・tar・coreutils。今回の固定コミットと先行公開版を隔離展開する。プレビューの統合位置は公開ツリーの `public/simulate/`。次の操作はTermuxの一時領域だけに適用する。

```sh
pkg install git python tar coreutils
printf '今回の固定コミット（40桁）: '
IFS= read -r commit
base=2f7551d2ac3fd8b29ab56810924403e186d971ef
repo=https://github.com/spe-flatvat/SPE.git
preview=handoff/chatgpt-rp024-pyodide-public-dependency-separation-20261231
site=handoff/rp024-v1-final-publication-20261231
stage=$(mktemp -d "${TMPDIR:-$PREFIX/tmp}/spe-rp024.XXXXXX")
git init "$stage/repo"
git -C "$stage/repo" fetch --depth=1 "$repo" "$base" "$commit"
git -C "$stage/repo" archive "$base" "$site" | tar -xf - -C "$stage"
git -C "$stage/repo" archive "$commit" "$preview" | tar -xf - -C "$stage"
(cd "$stage/$preview" && sha256sum -c SHA256SUMS.txt)
cp -a "$stage/$preview/public/simulate/." "$stage/$site/public/simulate/"
python -m http.server 8765 --bind 127.0.0.1 --directory "$stage/$site/public"
```

ブラウザで `http://127.0.0.1:8765/simulate/` を開く。0%初期値と−0.5%切替、0%への復帰、実質GDPと実質家計可処分所得、2055年度の表示値、READ・COMPARE・上級への移動を確認する。HTTPサーバーはTermuxでCtrl+Cを押して終了する。

再現時の固定データと描画JSは中級接続固定コミット `06a6f7264a7e1cb83f3f1a203bee064dbda20bec` の `pyodide/public/simulate/annual-v7.json` と `preview.js` を使用する。本納品のHTMLは部分納品での利用範囲と導線を記載している。
