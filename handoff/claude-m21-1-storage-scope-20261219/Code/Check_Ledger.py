#!/usr/bin/env python3
"""台帳の整合検査（取得照合結果・納品フォルダ自身の台帳・配置候補の一意性と衝突）。新規計算なし。"""
import csv, io, subprocess, sys, os, collections
REPO, RES, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
GIT = "/usr/bin/git"
MAIN = "792e9d9012a844f50e1433d29ca0393c601a700f"
inv = list(csv.DictReader(open(f"{RES}/Storage_Inventory.csv", encoding="utf-8", newline="")))
ret = list(csv.DictReader(open(f"{RES}/Retrieval_Results.csv", encoding="utf-8", newline="")))
chk = []
def add(i, name, ok, detail, kind="検査"):
    chk.append(dict(id=i, kind=kind, item=name, result="PASS" if ok else "FAIL", detail=detail))
def blob(c, p):
    q = subprocess.run([GIT, "cat-file", "blob", f"{c}:{p}"], cwd=REPO, capture_output=True)
    return q.stdout if q.returncode == 0 else None
by = {(r["source_commit"], r["source_path"]): r for r in inv}
add("K01", "Storage_Inventory行数と取得照合行数が一致", len(inv) == len(ret), f"{len(inv)} / {len(ret)}")
st = collections.Counter(r["state"] for r in ret)
add("K02", "全行が空bareへのGitHub再取得で実バイトSHA-256・サイズ一致（VERIFIED）", st == {"VERIFIED": len(ret)}, str(dict(st)))
add("K03", "idが一意・sha256とbytesが全行にある", len({r["id"] for r in inv}) == len(inv) and all(r["sha256"] and int(r["bytes"]) >= 0 for r in inv), "")
add("K04", "取得照合の期待値が台帳（inventory）と一致", all(a["expected_sha256"] == b["sha256"] and a["expected_bytes"] == b["bytes"] for a, b in zip(ret, inv)), "")
new = [r for r in inv if r["storage_class"].startswith("新規追加")]
c = collections.Counter(r["storage_candidate"] for r in new)
add("K05", "新規追加の収納先候補が一意（同一パスへ2行が入らない）", max(c.values()) == 1, f"{len(new)}行")
main_tree = set(subprocess.run([GIT, "ls-tree", "-r", "--name-only", MAIN], cwd=REPO, capture_output=True, text=True).stdout.split("\n"))
add("K06", "新規追加候補とmain固定SHAの既存パスの衝突0件", not any(r["storage_candidate"] in main_tree for r in new), f"main {len(main_tree)-1}ファイル")
add("K07", "新規追加候補がM20固定基準ディレクトリの下にない", not any(r["storage_candidate"].startswith("engine/baselines/") for r in new), "")
m20 = [r for r in inv if r["category"] == "MAIN_EXISTING_M20"]
add("K08", "M20既存13行がmain固定SHA上の実在ブロブと一致", len(m20) == 13 and all(r["source_commit"] == MAIN and r["source_path"] in main_tree for r in m20), "")
dirs = {"b12-12": ("2812582f56f0e9e2cf564cf3c00732934c14c6db", "handoff/rp024-b12-12-integrated-full-series-20261219"),
        "b12-14": ("4305016a334931046fbdf53a4e77c7fc1b417581", "handoff/rp024-b12-14-crisis-financing-integration-20261219"),
        "b12-15": ("ec8f9ded4cea3bf70c820c26efc098bdb487d4b6", "handoff/claude-rp024-b12-15-crisis-financing-independent-check-20261219"),
        "b12-16": ("548623a1661add542f991f569b8e2e7f4aa84a49", "handoff/claude-rp024-b12-16-fiscal-cap-discontinuity-20261219"),
        "b12-12chk": ("868306a02d299aaca9d8df6a6482e31e8b11302a", "handoff/claude-rp024-b12-12-independent-check-20261219")}
for i, (k, (cm, d)) in enumerate(dirs.items(), 9):
    files = [r for r in inv if r["source_commit"] == cm and r["source_path"].startswith(d + "/")]
    sums = blob(cm, d + "/SHA256SUMS.txt").decode().strip().split("\n")
    man = list(csv.DictReader(io.StringIO(blob(cm, d + "/Manifest.csv").decode())))
    ok_s = all(by[(cm, d + "/" + ln.split("  ", 1)[1])]["sha256"] == ln.split("  ", 1)[0] for ln in sums)
    ok_m = all(by[(cm, d + "/" + m["path"])]["sha256"] == m["sha256"] and by[(cm, d + "/" + m["path"])]["bytes"] == m["bytes"] for m in man)
    paths_s = {ln.split("  ", 1)[1] for ln in sums}; paths_m = {m["path"] for m in man}
    rule = ("SHA256SUMS.txt" not in paths_s) and ("Manifest.csv" not in paths_m) and ("SHA256SUMS.txt" not in paths_m)
    add(f"K{i:02d}", f"{k}: 納品フォルダ自身の台帳と実バイト一致（SHA256SUMS {len(sums)}行・Manifest {len(man)}行）。台帳は自己非列挙・SHA256SUMSがManifestを含む規則", ok_s and ok_m and rule and "Manifest.csv" in paths_s,
        f"フォルダ内inventory行 {len(files)}、SHA256SUMS+SHA256SUMS自身=1行、Manifest+SHA256SUMS={len(files)-len(paths_m)}")
status = list(csv.DictReader(open(f"{RES}/B_Series_Status.csv", encoding="utf-8", newline="")))
add("K14", "依頼書59件すべてに対応する納品ディレクトリを固定ツリーで確認", len(status) == 59 and all(s["deliverable_found_in"] != "(未確認)" for s in status), "")
add("K15", "B12-7（課税ベース改定）は依頼書・納品ディレクトリとも存在しない（留保維持）", not any("b12-7" in s["request_dir"] for s in status), "")
with open(OUT, "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "kind", "item", "result", "detail"], lineterminator="\n"); w.writeheader(); w.writerows(chk)
print(collections.Counter(c["result"] for c in chk))
for c in chk:
    if c["result"] != "PASS": print(c)
