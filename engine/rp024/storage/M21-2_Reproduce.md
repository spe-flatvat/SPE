# M21-2 収納候補の適用と起動前検査

Python 3.12、Git、UI用のPlaywrightとChromium headless shellを使用。GitHubからshallow指定なしで取得し、履歴を使ってrefを検査する。次のコマンドは納品フォルダから実行する。

```sh
set -eu
D="$(pwd)"
W="$(mktemp -d)"
git init --bare "$W/pins"
git -C "$W/pins" fetch --no-tags https://github.com/spe-flatvat/SPE.git \
  '+refs/heads/*:refs/remotes/origin/*' '+refs/tags/*:refs/tags/*'
git -C "$W/pins" worktree add --detach "$W/main-test" 792e9d9012a844f50e1433d29ca0393c601a700f
python -B "$D/Apply_Candidate.py" "$W/main-test"
python -B "$D/Preflight.py" "$W/pins" "$W/main-test"
python -B "$D/Check_UI_Smoke.py" "$W/main-test" /path/to/chromium-headless-shell
mkdir "$W/rebuilt"
python -B "$D/Generate_Candidate.py" "$W/pins" "$W/rebuilt"
python -B "$D/Check_Refs.py" "$W/pins" "$W/rebuilt"
sha256sum -c SHA256SUMS.txt
```

既存の再現コードはManifest内の元のパス名を使う。収納先で再現する際は `--engine` に適用済みの `engine/rp024/b11-4-engine` を指定し、B12-12 OFFは収納済み `code/Run_Full.py`、B12-14 ONは収納済み `code/Run_Financing.py` を起点とする。固定入力（B12-11、B12-12一式、B12-13等）はそれぞれの原本ディレクトリを固定SHAから別領域へ展開する。収納先の分割されたフォルダを元の平置き入力として渡すと、Manifestの相対パスが解決しない。元の入力パス、パッチ、固定Git参照は編集不要。

キャッシュは原本台帳の `<commit>/<path>` 形式。Preflight.pyは取得済みGitオブジェクトから各入力をこの形に置き、固定Fetch.pyのprepareを実行する。実計算時に必要な2本の作業ツリーは固定B12-11/B12-12の再現手順に従って展開して `<sha>.ready` を用意する。起動前検査ではネイティブ計算呼出しの直前で止める。両系列の全計算を運用確認として反復する必要はない。
