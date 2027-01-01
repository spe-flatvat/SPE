# Owner Termux｜RP-024・M24 管理文書の格納

既存originのSSH認証を使用します。最終格納対象は管理Markdown4点です。RP-024はPENDINGで記録します。正式完了の裁定は別途Ownerが行います。

## 1. 隔離worktreeで準備・照合

```bash
(
set -euo pipefail
cd /storage/emulated/0/Documents/SPE
git status --short
read -r -p '固定納品コミットSHA: ' delivery
[[ "$delivery" =~ ^[0-9a-f]{40}$ ]]
package=handoff/chatgpt-rp024-m24-management-update-20270101
base=e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4
git fetch --no-tags origin refs/heads/work/chatgpt-handoff
git merge-base --is-ancestor "$delivery" FETCH_HEAD
git fetch --no-tags origin refs/heads/main
[[ "$(git rev-parse FETCH_HEAD)" == "$base" ]] || { echo 'STOP main基底不一致'; exit 1; }
tmp=$(mktemp -d)
git config --global --add safe.directory "$tmp/main"
git worktree add --detach "$tmp/main" "$base"
git show "$delivery:$package/Install.py" > "$tmp/Install.py"
cd "$tmp/main"
python "$tmp/Install.py" stage "$delivery"
git diff --cached --name-status
git diff --cached
printf '管理文書格納用worktree = %s\n' "$tmp/main"
)
```

## 2. Ownerによる差分確定後のcommit・push・固定版照合

```bash
(
set -euo pipefail
read -r -p '表示されたworktreeの絶対パス: ' worktree
read -r -p '固定納品コミットSHA: ' delivery
[[ "$delivery" =~ ^[0-9a-f]{40}$ ]]
cd "$worktree"
base=e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4
helper="$(dirname "$worktree")/Install.py"
[[ "$(git rev-parse HEAD)" == "$base" ]]
git diff --quiet
python "$helper" verify "$delivery" "$(git write-tree)"
[[ "$(git ls-remote --exit-code origin refs/heads/main | cut -f1)" == "$base" ]] || { echo 'STOP main更新を検知'; exit 1; }
git commit -m 'Record RP-024 publication and M24 Engine v7.0 status'
placed=$(git rev-parse HEAD)
printf '格納コミット = %s\n' "$placed"
python "$helper" verify "$delivery" "$placed"
git push origin "$placed:refs/heads/main"
git fetch --no-tags origin refs/heads/main
[[ "$(git rev-parse FETCH_HEAD)" == "$placed" ]]
remote=$(git remote get-url origin)
proof="$(dirname "$worktree")/proof"
git init -q "$proof"
git -C "$proof" remote add origin "$remote"
git -C "$proof" fetch --no-tags --depth=1 --filter=blob:none origin "$placed" "$base" "$delivery"
cd "$proof"
python "$helper" verify "$delivery" "$placed"
printf 'main事後照合 PASS = %s\n' "$placed"
)
```
