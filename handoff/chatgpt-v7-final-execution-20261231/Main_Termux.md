# Owner用 M24改訂版 main 格納手順

正式採用・main格納をOwnerが裁定した後に実行。格納先は新設の engine/m24_v7_candidate。既存 engine/m24_v1 は基底として参照する。Main_Install_Manifest.csv は格納対象、実バイト数、SHA-256の一覧。

```bash
set -euo pipefail
cd /storage/emulated/0/Documents/SPE
read -r -p 'Ownerが採用裁定した軽量成果コミットSHA: ' delivery_commit
[[ $delivery_commit =~ ^[0-9a-f]{40}$ ]]
git fetch --no-tags origin refs/heads/work/chatgpt-handoff
git merge-base --is-ancestor "$delivery_commit" FETCH_HEAD
git fetch --no-tags origin refs/heads/main
main_before=$(git rev-parse FETCH_HEAD)
ship=handoff/chatgpt-v7-final-execution-20261231
owner_work=$(mktemp -d)
git worktree add --detach "$owner_work/main" "$main_before"
git worktree add --detach "$owner_work/delivery" "$delivery_commit"
src="$owner_work/delivery/$ship"
(cd "$src" && sha256sum -c SHA256SUMS.txt)
(cd "$src" && sha256sum -c Main_Install_SHA256SUMS.txt)
git -C "$owner_work/main" diff --exit-code 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 -- engine/m24_v1
target=engine/m24_v7_candidate
dest="$owner_work/main/$target"
test ! -e "$dest"
mkdir -p "$dest"
while IFS= read -r line; do
  file=${line#*  }
  [[ "$file" =~ ^[a-zA-Z0-9_./-]+$ && "$file" != /* && "$file" != *..* ]]
  install -D -m "$(stat -c %a "$src/$file")" "$src/$file" "$dest/$file"
done < "$src/Main_Install_SHA256SUMS.txt"
cp "$src/Main_Install_Manifest.csv" "$src/Main_Install_SHA256SUMS.txt" "$dest/"
(cd "$dest" && sha256sum -c Main_Install_SHA256SUMS.txt)
git -C "$owner_work/main" add -- "$target"
git -C "$owner_work/main" diff --cached --name-status
git -C "$owner_work/main" commit -m 'Add Owner-approved SPE engine revision'
placed=$(git -C "$owner_work/main" rev-parse HEAD)
git -C "$owner_work/main" push origin "$placed:refs/heads/main"
git -C "$owner_work/main" fetch origin refs/heads/main
git -C "$owner_work/main" merge-base --is-ancestor "$placed" FETCH_HEAD
git -C "$owner_work/main" worktree add --detach "$owner_work/verify" "$placed"
(cd "$owner_work/verify/$target" && sha256sum -c "$src/Main_Install_SHA256SUMS.txt")
cmp "$src/Main_Install_Manifest.csv" "$owner_work/verify/$target/Main_Install_Manifest.csv"
cmp "$src/Main_Install_SHA256SUMS.txt" "$owner_work/verify/$target/Main_Install_SHA256SUMS.txt"
printf 'Placed commit %s\n' "$placed"
```

この納品ではコマンドの構文とローカル複製での適用を確認する。OwnerのTermux実機、mainへのcommit・pushは別工程。
