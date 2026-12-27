#!/usr/bin/env bash
set -euo pipefail
kit=$(realpath "${1:?納品フォルダを指定してください}")
work=$(realpath -m "${2:-$HOME/spe-m24aj-custom}")
mkdir -p "$work"
mapfile -t fixed < <(python -c '
import json, sys
with open(sys.argv[1]) as stream:
    pins = json.load(stream)
for name in ("prior", "engine", "m22", "prior_directory", "engine_directory", "m22_directory"):
    print(pins[name])
' "$kit/Compatibility.json")
[[ ${#fixed[@]} -eq 6 ]]
prior=${fixed[0]}
engine=${fixed[1]}
m22=${fixed[2]}
ui_dir=${fixed[3]}
engine_dir=${fixed[4]}
m22_dir=${fixed[5]}
repository=https://github.com/spe-flatvat/SPE.git
sources="$work/sources.git"
root="$work/m22-${m22:0:12}-engine-${engine:0:12}"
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
  printf '%s %s\n' "$m22" "$engine" > "$root/.spe-ready"
fi
[[ $(cat "$root/.spe-ready") == "$m22 $engine" ]]
python "$kit/Build_Static.py" "$root" "$work/fixed-engine/Config" "$work/fixed-ui" "$work/site"
printf '\npython %q %q\n' "$kit/Serve.py" "$work/site"
