#!/usr/bin/env bash
set -euo pipefail
stop() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
mode=${1:-}
delivery=${2:-}
[[ $# == 2 && ( $mode == --check || $mode == --push ) ]] || stop "usage: Apply_Main.sh --check|--push DELIVERY_SHA"
[[ $delivery =~ ^[a-f0-9]{40}$ ]] || stop "use the fixed 40-character handoff SHA"
base=2d168a8bc17e6879d3fa1614e0159568514729c6
candidate=5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
manifest_sha=ccd2cce1acfbf78a2ee19f8b52008d50896aba78883a934750f79de4c64e1975
path=handoff/chatgpt-m24-v1-final-baseline-main-preparation-20261229/Main_Integration_Manifest.csv
[[ -z $(git status --porcelain=v1 --untracked-files=all) ]] || stop "working tree is not clean"
for url in "$(git remote get-url origin)" "$(git remote get-url --push origin)"; do
    case "$url" in
        https://github.com/spe-flatvat/SPE|https://github.com/spe-flatvat/SPE.git|git@github.com:spe-flatvat/SPE|git@github.com:spe-flatvat/SPE.git|ssh://git@github.com/spe-flatvat/SPE|ssh://git@github.com/spe-flatvat/SPE.git) ;;
        *) stop "origin does not point to spe-flatvat/SPE" ;;
    esac
done
remote_main() { git ls-remote --exit-code origin refs/heads/main | cut -f1; }
[[ $(remote_main) == "$base" ]] || stop "remote main changed; obtain a new candidate"
git fetch --no-tags origin "$delivery" refs/heads/main
[[ $(git rev-parse "$delivery^2") == "$candidate" ]] || stop "unexpected handoff candidate"
parents=$(git cat-file -p "$candidate" | awk '/^$/{exit} /^parent /{print $2}')
[[ $parents == "$base" ]] || stop "candidate is not a direct child of the expected main"
verify() {
    python - "$1" "$base" "$delivery" "$path" "$manifest_sha" <<'PY'
import csv
import hashlib
import io
import subprocess
import sys

candidate, base, delivery, path, expected = sys.argv[1:]
def git(*args):
    return subprocess.check_output(["git", *args])
def require(value, message):
    if not value:
        sys.exit("STOP: " + message)

manifest = git("show", f"{delivery}:{path}")
require(hashlib.sha256(manifest).hexdigest() == expected, "manifest SHA-256 mismatch")
rows = list(csv.DictReader(io.StringIO(manifest.decode())))
changes = git("diff", "--name-status", "--no-renames", base, candidate).decode().splitlines()
require(sorted(changes) == sorted("A\t" + row["path"] for row in rows), "candidate path list mismatch")
for row in rows:
    name = row["path"]
    require(row["operation"] == "A" and name.startswith("engine/m24_v1/"), f"unexpected path {name}")
    mode, kind, oid = git("ls-tree", candidate, "--", name).decode().split("\t", 1)[0].split()
    require((mode, kind, oid) == (row["mode"], "blob", row["git_blob"]), f"Git blob mismatch: {name}")
    data = git("show", f"{candidate}:{name}")
    require(len(data) == int(row["bytes"]) and hashlib.sha256(data).hexdigest() == row["sha256"], f"bytes differ: {name}")
print(f"{candidate}: verified {len(rows)} paths against the fixed manifest")
PY
}
git -c core.whitespace=cr-at-eol,-blank-at-eol,-blank-at-eof,-space-before-tab diff --check "$base" "$candidate"
git diff --stat "$base" "$candidate"
verify "$candidate"
if [[ $mode == --check ]]; then exit 0; fi
[[ $(remote_main) == "$base" ]] || stop "remote main changed after verification"
git push origin "$candidate:refs/heads/main"
git fetch --no-tags origin refs/heads/main
actual=$(git rev-parse FETCH_HEAD)
[[ $actual == "$candidate" && $(remote_main) == "$candidate" ]] || stop "remote main does not match the verified candidate"
verify "$actual"
