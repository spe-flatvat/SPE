# Owner向け main 格納手順

Owner裁定後に実行します。作業ツリーを新設し、既存の正式版 `engine/m24_v1/` を基底として保持し、候補の公開採用対象だけを新設パスに格納します。裁定で別の採否・格納パスを決めた場合はその内容に合わせてください。

```bash
set -euo pipefail
cd /storage/emulated/0/Documents/SPE
read -r -p 'Ownerが採用裁定した納品コミットSHA: ' delivery_commit
[[ $delivery_commit =~ ^[0-9a-f]{40}$ ]]
git fetch --no-tags origin refs/heads/work/chatgpt-handoff
git merge-base --is-ancestor "$delivery_commit" FETCH_HEAD
git fetch --no-tags origin refs/heads/main
main_before=$(git rev-parse FETCH_HEAD)
ship=handoff/chatgpt-v7-final-integration-20261231
owner_work=$(mktemp -d)
git worktree add --detach "$owner_work/main" "$main_before"
git worktree add --detach "$owner_work/delivery" "$delivery_commit"
src="$owner_work/delivery/$ship"
(cd "$src" && sha256sum -c SHA256SUMS.txt)
git -C "$owner_work/main" diff --exit-code 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 -- engine/m24_v1
target=engine/m24_v7_candidate
dest="$owner_work/main/$target"
test ! -e "$dest"
mkdir -p "$dest/code" "$dest/config" "$dest/data"
for file in run.sh Reproduce.md Integration.md Publication.md Comparison.html \
  code/Apply.sh code/BaseAccount.py code/InitialAccount.patch code/Integrated.patch \
  code/InvestmentResponse.diff code/Checks.py code/Publish.py code/Comparison.template.html \
  config/Fixed_Dependencies.csv config/Runtime_SHA256SUMS.txt config/Population.csv config/Representative.txt \
  data/Annual.csv data/Comparison.json data/comparison-data.js data/Checks.csv data/Run_Status.csv; do
  cp "$src/$file" "$dest/$file"
  cmp "$src/$file" "$dest/$file"
done
cp -R "$src/inputs" "$dest/inputs"
cp -R "$src/Runtime" "$dest/Runtime"
diff -r "$src/Runtime" "$dest/Runtime"
diff -r "$src/inputs" "$dest/inputs"
(cd "$dest" && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$owner_work/expected.sha256"
git -C "$owner_work/main" add -- "$target"
git -C "$owner_work/main" diff --cached --name-status
git -C "$owner_work/main" commit -m 'Add Owner-approved SPE engine revision'
placed=$(git -C "$owner_work/main" rev-parse HEAD)
git -C "$owner_work/main" push origin "$placed:refs/heads/main"
git -C "$owner_work/main" fetch origin refs/heads/main
git -C "$owner_work/main" merge-base --is-ancestor "$placed" FETCH_HEAD
git -C "$owner_work/main" worktree add --detach "$owner_work/verify" "$placed"
(cd "$owner_work/verify/$target" && sha256sum -c "$owner_work/expected.sha256")
printf 'Placed commit %s\n' "$placed"
```
