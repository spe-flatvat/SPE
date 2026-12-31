#!/usr/bin/env bash
set -euo pipefail
pack=$(cd "$(dirname "$0")" && pwd)
remote=https://github.com/spe-flatvat/SPE.git
base=d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
source=8ed95499f09014ca104a1d924013627eaacbc051
srcdir=handoff/rp024-v1-final-publication-revised-20261231
mode=${1:-}
work=${2:?隔離作業先を指定してください}
[[ "$work" == "${TMPDIR:-$PREFIX/tmp}"/spe-rp024-install.*/work ]]
[[ "$(realpath -m "$work")" == "$work" ]]
[[ $(git ls-remote "$remote" refs/heads/main | cut -f1) == "$base" ]] || { echo 'main changed. Stop.' >&2; exit 1; }
verify() {
  local bytes hash
  local result
  result=$(python -c 'import hashlib,sys; b=sys.stdin.buffer.read(); print(len(b),hashlib.sha256(b).hexdigest())')
  read -r bytes hash <<< "$result"
  [[ "$bytes" == "$1" && "$hash" == "$2" ]]
}
if [[ "$mode" == prepare ]]; then
  [[ ! -e "$work" ]]
  git clone --depth=1 --filter=blob:none --sparse --branch main "$remote" "$work"
  git -C "$work" sparse-checkout set public policies docs proposals
  [[ $(git -C "$work" rev-parse HEAD) == "$base" ]]
  git -C "$work" fetch --depth=1 origin "$source"
  while IFS=$'\t' read -r path size sha; do
    [[ "$path" == source ]] && continue
    git -C "$work" show "$source:$srcdir/$path" | verify "$size" "$sha"
  done < "$pack/Source.tsv"
  while IFS=$'\t' read -r from path size sha change; do
    [[ "$from" == source ]] && continue
    verify "$size" "$sha" < "$pack/payload/$path"
    mkdir -p "$work/$(dirname "$path")"
    cp "$pack/payload/$path" "$work/$path"
    verify "$size" "$sha" < "$work/$path"
    git -C "$work" add -- "$path"
  done < "$pack/Placement.tsv"
elif [[ "$mode" != publish ]]; then
  echo 'Usage: Install.sh prepare|publish ABSOLUTE_WORK_DIR' >&2
  exit 2
fi
[[ $(git -C "$work" remote get-url origin) == "$remote" ]]
[[ $(git -C "$work" rev-parse HEAD) == "$base" ]]
[[ $(git -C "$work" branch --show-current) == main ]]
git -C "$work" diff --quiet
git -C "$work" diff --cached --name-status "$base" | diff -u "$pack/Diff.tsv" -
while IFS=$'\t' read -r from path size sha change; do
  [[ "$from" == source ]] && continue
  git -C "$work" show ":$path" | verify "$size" "$sha"
done < "$pack/Placement.tsv"
git -C "$work" --no-pager diff --cached --stat
if [[ "$mode" == prepare ]]; then
  printf '準備完了 %s\n' "$work"
  exit 0
fi
git -C "$work" --no-pager diff --cached
printf 'Android確認と差分確認を終え、commit/pushする場合のみ PUBLISH と入力: '
IFS= read -r confirm
[[ "$confirm" == PUBLISH ]]
[[ $(git -C "$work" ls-remote origin refs/heads/main | cut -f1) == "$base" ]]
git -C "$work" commit -m 'Publish SPE Version 1.0 (Hatsuyume)'
commit=$(git -C "$work" rev-parse HEAD)
git -C "$work" push origin HEAD:refs/heads/main
git -C "$work" fetch --depth=1 origin refs/heads/main
[[ $(git -C "$work" rev-parse FETCH_HEAD) == "$commit" ]]
retrieval=$(mktemp -d "$(dirname "$work")/post-push.XXXXXX")
git -C "$retrieval" init -q
git -C "$retrieval" remote add origin "$remote"
git -C "$retrieval" fetch --depth=1 --filter=blob:none origin "$commit"
while IFS=$'\t' read -r from path size sha change; do
  [[ "$from" == source ]] && continue
  git -C "$retrieval" show "$commit:$path" | verify "$size" "$sha"
done < "$pack/Placement.tsv"
printf 'main固定版 %s を独立取得し39点照合済み\n' "$commit"
printf 'ActionsのPagesデプロイ完了後に確認 https://spe-flatvat.github.io/SPE/\n'
