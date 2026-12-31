# Owner Termux最終格納

以下でGitHub handoff固定版を隔離取得し、配布台帳と配置資材を確認する。最終納品報告の40桁コミットを入力する。

```bash
pkg install -y git python coreutils tar
printf 'handoff固定コミット: '
IFS= read -r handoff
stage=$(mktemp -d "${TMPDIR:-$PREFIX/tmp}/spe-rp024-install.XXXXXX")
packpath=handoff/chatgpt-rp024-v1-main-install-20261231
git init -q "$stage/handoff"
git -C "$stage/handoff" fetch --depth=1 https://github.com/spe-flatvat/SPE.git "$handoff" &&
git -C "$stage/handoff" archive "$handoff" "$packpath" | tar -xf - -C "$stage"
pack="$stage/$packpath"
(cd "$pack" && sha256sum -c SHA256SUMS.txt) &&
bash "$pack/Install.sh" prepare "$stage/work"
```

準備成功後、`python -m http.server 8765 --bind 127.0.0.1 --directory "$stage/work/public"` で起動し、Android Chromeで `http://127.0.0.1:8765/` を確認する。READ・COMPARE・上級の移動、COMPAREの0%と−0.5%切替・表内の横スクロール、公開注記と外部リンク、Notebookの取得、中級の公開対象外表示を確認する。グラフのプルダウン化は公開後対応。HTTPはCtrl+Cで停止する。

GitHubへの書込認証とGitの名前・メールを準備してから、同じTermuxセッションで以下を実行する。差分が表示され、Ownerが `PUBLISH` と入力した場合に限り、通常のcommitとpushが進む。mainが進んでいれば停止する。

```bash
bash "$pack/Install.sh" publish "$stage/work"
```

push後にスクリプトが新しいmain固定版から39点を独立取得して実バイトを照合する。GitHub ActionsのPagesデプロイが成功した後、[公開URL](https://spe-flatvat.github.io/SPE/)で初夢版のトップ・COMPARE・上級および中級の公開対象外表示を確認する。デプロイ確認後にOwnerがRP-024の完了を裁定する。
