#!/bin/sh
# M21-3 §3 準備: 固定入力の自己回収（M21-1台帳385件→<commit>/<path>キャッシュ、固定作業ツリー2本、B12-11 Manifest）。
# usage: Prepare_Native.sh <W(未作成)> <M21-1台帳 Storage_Inventory.csv> <Retrieve_Verify.py>
set -eu
W=$1; INV=$2; RV=$3; G=/usr/bin/git
B11=f27714111eef85defac5b4d70aa8950ed2642849
mkdir -p "$W"
python3 -B "$RV" --inventory "$INV" --results "$W/Retrieval_Results.csv" --workdir "$W/bare" --materialize "$W/cache" --jobs 4
for s in 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 235d6e78e4c57d5335a26d8abe0da9429b3462a8; do
  $G -C "$W/bare" fetch --no-tags -q --depth 1 https://github.com/spe-flatvat/SPE "$s:refs/heads/t_${s%${s#????????}}"
  mkdir -p "$W/trees/$s"; $G -C "$W/bare" archive "$s" | tar -x -C "$W/trees/$s"; : > "$W/trees/$s.ready"
done
# B12-11 固定入力のManifest（M21-2が185件に加えず同一固定SHAから取得したもの）
D=$(ls -d "$W"/cache/$B11/handoff/*b12-11*)
$G -C "$W/bare" cat-file blob "$B11:handoff/$(basename "$D")/Manifest.csv" > "$D/Manifest.csv"
# commit存在スタンプ（native gitシムの `cat-file -e` が api.github.com へ問い合わせる箇所の環境適応。固定コミットが取得済みbareに在ることで代替）
for c in $(ls "$W/cache"); do
  [ ${#c} -eq 40 ] && $G -C "$W/bare" cat-file -e "$c^{commit}" 2>/dev/null && : > "$W/cache/$c.commit" || true
done
echo "cache files: $(find "$W/cache" -type f | wc -l)"; ls "$W/trees"; echo "fixed dir: $D"
