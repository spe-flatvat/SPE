#!/usr/bin/env bash
set -euo pipefail
kit=$(realpath "${1:?納品フォルダを指定してください}")
work=$(realpath -m "${2:-$HOME/spe-m24aj-custom}")
mkdir -p "$work"
prior=bc26025c94cb5f920be7035ea8039e733aac231f
engine=2aa1e96575d3ddc7dc542f056c4dfae9fd1df028
m22=9a96881749a195dc739e938c9da17b8ba026c015
repository=https://github.com/spe-flatvat/SPE.git
ui_dir=handoff/chatgpt-pyodide-policy-ui-20261227
engine_dir=handoff/claude-m24aj-crisis-finance-recovery-20261227
m22_dir=handoff/chatgpt-m22-integrated-runtime-20261224
sources="$work/sources.git"
root="$work/m22-m24aj"
if [[ ! -d "$sources" ]]; then git init --bare -q "$sources"; fi
git -C "$sources" fetch --depth=1 "$repository" "$prior" "$engine" "$m22"
mkdir -p "$work/fixed-ui" "$work/fixed-engine" "$work/fixed-m22"
git -C "$sources" archive "$prior" "$ui_dir"/{Browser.py,packages.json,cases.json,Runtime_Assets.json,Fetch_Runtime.py,Input_Catalog.json,specs} |
  tar -x -C "$work/fixed-ui" --strip-components=2
git -C "$sources" archive "$engine" "$engine_dir"/{Runtime/bank_cb,Config} |
  tar -x -C "$work/fixed-engine" --strip-components=2
git -C "$sources" archive "$m22" "$m22_dir" |
  tar -x -C "$work/fixed-m22" --strip-components=2
(cd "$work/fixed-m22" && sha256sum -c SHA256SUMS.txt)
if [[ ! -f "$root/.spe-ready" ]]; then
  if [[ -e "$root" ]]; then
    echo "未完了のM22準備フォルダが残っています。別の作業フォルダを指定してください。" >&2
    exit 1
  fi
  bash "$work/fixed-m22/Setup.sh" "$root"
  mkdir "$root/stages/m22-original"
  mv "$root/stages/bank_cb" "$root/stages/m22-original/"
  cp -a "$work/fixed-engine/Runtime/bank_cb" "$root/stages/"
  touch "$root/.spe-ready"
fi
python "$kit/Build_Static.py" "$root" "$work/fixed-engine/Config" "$work/fixed-ui" "$work/site"
printf '\npython -m http.server 8765 --bind 127.0.0.1 --directory "%s"\n' "$work/site"
