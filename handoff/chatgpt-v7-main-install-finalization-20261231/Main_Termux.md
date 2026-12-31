# Owner Termux｜Engine v7.0 main格納

Termuxのbashで実行します。固定納品コミットSHAは引渡しメッセージに記載。以下は専用worktreeをTermuxの私有一時領域に作成します。格納先は `engine/m24_v7_candidate/`、旧M24の配置は維持されます。GitとPython 3を使用します。

```bash
(
set -euo pipefail
cd /storage/emulated/0/Documents/SPE
git status --short
read -r -p 'Work最終納品コミットSHA: ' delivery
[[ "$delivery" =~ ^[0-9a-f]{40}$ ]]
base=5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
old=41f11002c4629b8753d29b519f4144f3f080845a
package=handoff/chatgpt-v7-main-install-finalization-20261231
target=engine/m24_v7_candidate

git fetch --no-tags origin refs/heads/work/chatgpt-handoff
git merge-base --is-ancestor "$delivery" FETCH_HEAD
git cat-file -e "$old^{commit}"
git fetch --no-tags origin refs/heads/main
[[ "$(git rev-parse FETCH_HEAD)" == "$base" ]] || { echo 'STOP: main基底不一致'; exit 1; }

owner_dir=$(mktemp -d)
git worktree add --detach "$owner_dir/main" "$base"
git show "$delivery:$package/Install.py" > "$owner_dir/Install.py"
cd "$owner_dir/main"
[[ -z "$(git status --porcelain)" ]]
python "$owner_dir/Install.py" prepare "$delivery"
git diff --cached --quiet -- . ":(exclude)$target" || { echo 'STOP: 対象外差分'; exit 1; }
[[ -z "$(git ls-tree HEAD "$target")" ]]
git diff --cached --name-status
git diff --cached --stat
read -r -p 'この差分をcommitしmainへpushする場合は INSTALL: ' answer
[[ "$answer" == INSTALL ]]
git commit -m 'Install Owner-approved SPE Engine v7.0'
placed=$(git rev-parse HEAD)
[[ "$(git rev-parse HEAD^)" == "$base" ]]
git diff --quiet "$base" "$placed" -- . ":(exclude)$target"
python "$owner_dir/Install.py" verify "$delivery" "$placed"
[[ "$(git ls-remote --exit-code origin refs/heads/main | cut -f1)" == "$base" ]] || { echo 'STOP: main更新を検知'; exit 1; }
printf 'Prepared commit: %s\n' "$placed"
git push origin "$placed:refs/heads/main"
git fetch --no-tags origin refs/heads/main
[[ "$(git rev-parse FETCH_HEAD)" == "$placed" ]] || { echo 'STOP: remote main SHA不一致'; exit 1; }

# 元のローカルGitオブジェクトを参照しない新規リポジトリで事後取得。
remote_url=$(git remote get-url origin)
git init -q "$owner_dir/verify"
git -C "$owner_dir/verify" fetch --no-tags --depth=1 "$remote_url" "$placed" "$delivery" "$old"
cd "$owner_dir/verify"
python "$owner_dir/Install.py" verify "$delivery" "$placed"
printf 'main placement SHA: %s\nWorktree: %s\n' "$placed" "$owner_dir/main"
)
```

push成功後に事後取得が失敗した場合は、表示されたcommit SHAを使い、`verify` の手順から再開してください。検証成功時にmain格納レシートへ固定SHAを記録します。
