#!/usr/bin/env python3
"""保全タグ候補2本と既存main・タグによる固定Commitの包含を実gitで確認（merge-base --is-ancestor）。タグは作成しない。
usage: Check_Tags.py <bare(全heads/tags fetch済み)> <M21-1 Storage_Inventory.csv> <追加要求shim_requests.log> <Unresolved_References.csv> <out csv>"""
import csv, subprocess, sys
bare, inv, shim, unres, out = sys.argv[1:6]
G = "/usr/bin/git"
MAIN = "792e9d9012a844f50e1433d29ca0393c601a700f"
CAND = {"m21-rp024-storage-source-1": "4305016a334931046fbdf53a4e77c7fc1b417581", "m21-rp024-storage-source-2": "548623a1661add542f991f569b8e2e7f4aa84a49"}
def g(*a): return subprocess.run([G, "-C", bare, *a], capture_output=True, text=True)
def anc(a, b): return g("merge-base", "--is-ancestor", a, b).returncode == 0
tags = {l.split()[0]: l.split()[1] for l in g("for-each-ref", "--format=%(refname:short) %(objectname)", "refs/tags").stdout.strip().split("\n")}
heads = {l.split()[0]: l.split()[1] for l in g("for-each-ref", "--format=%(refname:short) %(objectname)", "refs/remotes/origin").stdout.strip().split("\n")}
def dep_commits():
    s = {r["source_commit"] for r in csv.DictReader(open(inv, encoding="utf-8"))}
    return sorted(s)
def classify(c):
    ex = {"main": anc(c, MAIN)}
    for t, o in tags.items(): ex["tag:" + t] = anc(c, o)
    base = any(ex.values())
    cand = {k: anc(c, v) for k, v in CAND.items()}
    br = [h for h, o in heads.items() if anc(c, o)]
    return base, ex, cand, br
rows = []
def run(group, commits):
    for c in commits:
        if g("cat-file", "-e", c + "^{commit}").returncode: rows.append(dict(group=group, commit=c, exists_in_bare="no", covered_by_existing_main_tags="", covered_by_candidates="", covered_total="", branches_containing="")); continue
        base, ex, cand, br = classify(c)
        rows.append(dict(group=group, commit=c, exists_in_bare="yes", covered_by_existing_main_tags="|".join(k for k, v in ex.items() if v), covered_by_candidates="|".join(k for k, v in cand.items() if v),
                         covered_total="yes" if base or any(cand.values()) else "NO", branches_containing=str(len(br)) + ":" + "|".join(br[:3])))
run("M21-1台帳の固定Commit", dep_commits())
extra = sorted({l.split("\t")[0] for l in open(shim) if l.strip()})
run("M21-3実行で要求された台帳外Commit", extra)
un = sorted({r["sha"] for r in csv.DictReader(open(unres, encoding="utf-8")) if r["git_type"] == "commit"})
run("M21-1の台帳外参照SHA（commit型）", un)
with open(out, "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
import collections
for grp in dict.fromkeys(r["group"] for r in rows):
    rr = [r for r in rows if r["group"] == grp]
    print(grp, len(rr), "全体被覆", sum(r["covered_total"] == "yes" for r in rr), "既存main/タグのみで被覆", sum(bool(r["covered_by_existing_main_tags"]) for r in rr),
          "候補1", sum("source-1" in r["covered_by_candidates"] for r in rr), "候補2", sum("source-2" in r["covered_by_candidates"] for r in rr), "未被覆", [r["commit"][:8] for r in rr if r["covered_total"] != "yes"])
# 各候補の単独性: 候補を除いた被覆
for k, v in CAND.items():
    print(k, v[:8], "存在", g("cat-file", "-e", v + "^{commit}").returncode == 0, "含むhead", [h for h, o in heads.items() if anc(v, o)][:4])
