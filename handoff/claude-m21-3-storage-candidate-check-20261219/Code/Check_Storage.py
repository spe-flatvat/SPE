#!/usr/bin/env python3
"""M21-3 §1-2: M21-2 納品207原本の自己取得・照合、候補185件の同一性・Gitモード・配置、固定mainへの一時適用。
usage: Check_Storage.py <work_dir(未作成)> <results_dir>   mainへは書き込まない（一時bare＋一時worktreeのみ）。"""
import csv, hashlib, io, os, subprocess, sys, collections
GIT = "/usr/bin/git"
URL = "https://github.com/spe-flatvat/SPE"
M212 = "9df40257b19c90e827d4c134b1722d855d1ea643"; M211 = "dcfe525cb13314b87cbbb111fb47e4d76c8499df"
MAIN = "792e9d9012a844f50e1433d29ca0393c601a700f"
D212 = "handoff/m21-2-storage-candidate-20261219"; D211 = "handoff/claude-m21-1-storage-scope-20261219"
W, R = sys.argv[1], sys.argv[2]
os.makedirs(W); bare = W + "/bare"; os.makedirs(bare)
def g(*a, cwd=bare, inp=None, check=True):
    p = subprocess.run([GIT, *a], cwd=cwd, capture_output=True, input=inp)
    if check and p.returncode: raise SystemExit(f"git {a}: {p.stderr.decode()[:300]}")
    return p.stdout
g("init", "--bare", "-q")
for s in (M212, M211, MAIN):
    g("fetch", "--no-tags", "-q", URL, f"{s}:refs/heads/c_{s[:8]}")
sha = lambda d: hashlib.sha256(d).hexdigest()
rows = []
def rec(i, item, ok, detail, kind="PASS"):
    rows.append(dict(id=i, item=item, result=("PASS" if ok else "FAIL") if kind == "PASS" else kind, detail=detail))
# --- 1. 207原本
tree = g("ls-tree", "-r", "-z", M212, D212 + "/").decode().split("\0")[:-1]
ent = {}
for t in tree:
    meta, path = t.split("\t", 1); mode, typ, blobid = meta.split()
    ent[path[len(D212) + 1:]] = (mode, blobid)
data = {p: g("cat-file", "blob", b) for p, (m, b) in ent.items()}
rec("M01", "M21-2固定版から全納品原本を自己取得（空bare・GitHub）", len(data) == 207, f"{len(data)}件（うちCandidate/ {sum(p.startswith('Candidate/') for p in data)}件）")
sums = {ln.split("  ", 1)[1]: ln.split("  ", 1)[0] for ln in data["SHA256SUMS.txt"].decode().strip().split("\n")}
man = {m["path"]: m for m in csv.DictReader(io.StringIO(data["Manifest.csv"].decode()))}
miss = [p for p in sums if p not in data]
bad = [p for p in sums if p in data and sha(data[p]) != sums[p]]
rec("M02", f"SHA256SUMS掲載{len(sums)}件の実バイトSHA-256", not miss and not bad, f"欠落{len(miss)} 不一致{len(bad)}")
badm = [p for p, m in man.items() if p not in data or sha(data[p]) != m["sha256"] or len(data[p]) != int(m["bytes"])]
rec("M03", f"Manifest掲載{len(man)}件の実バイト・サイズ", not badm, f"不一致{len(badm)}")
rest = sorted(set(data) - set(sums) - set(man))
rec("M04", "台帳に載らない納品原本（自己参照を除く）", True, f"SHA256SUMS外・Manifest外={len(rest)}件: " + ";".join(rest[:6]) + ("…" if len(rest) > 6 else ""), "INFO")
rec("M05", "台帳の自己参照規則（SHA256SUMS⊄Manifest、Manifest∈SHA256SUMS、SHA256SUMS自身は自己非列挙）", "SHA256SUMS.txt" not in man and "SHA256SUMS.txt" not in sums and "Manifest.csv" in sums or ("SHA256SUMS.txt" in sums), f"Manifest自己列挙={'Manifest.csv' in man} SHA256SUMS自己列挙={'SHA256SUMS.txt' in sums} Manifestを含む={'Manifest.csv' in sums}", "INFO")
# --- 候補185と M21-1台帳
inv = list(csv.DictReader(io.StringIO(g("cat-file", "blob", f"{M211}:{D211}/Results/Storage_Inventory.csv").decode())))
newrows = [r for r in inv if r["storage_class"].startswith("新規追加")]
sm = list(csv.DictReader(io.StringIO(data["Storage_Manifest.csv"].decode())))
rec("M06", "Storage_Manifest行数＝M21-1台帳の新規追加行数", len(sm) == len(newrows) == 185 and sum(int(r["bytes"]) for r in sm) == 23673195, f"{len(sm)} / {len(newrows)}、合計{sum(int(r['bytes']) for r in sm)}")
i211 = {r["storage_candidate"]: r for r in newrows}
mism = []; modebad = []; blobbad = []; bytebad = []; layout = []
for r in sm:
    p = r["main_path"]; a = i211.get(p)
    if not a or (a["source_commit"], a["source_path"], a["sha256"], a["bytes"]) != (r["source_commit"], r["source_path"], r["sha256"], r["bytes"]): mism.append(p)
    cf = data.get("Candidate/" + p)
    if cf is None or sha(cf) != r["sha256"] or len(cf) != int(r["bytes"]): bytebad.append(p)
    src = g("ls-tree", r["source_commit"] + "^{tree}" if False else r["source_commit"], r["source_path"]).decode().split()
    # 固定ソースコミットのGitモード・blob
    try:
        smode, _, sblob = src[0], src[1], src[2]
    except IndexError:
        smode = sblob = None
    cmode = ent.get("Candidate/" + p, (None, None))[0]
    if not (smode == r["git_mode"] == (cmode if cmode else None)): modebad.append((p, smode, r["git_mode"], cmode))
    if sblob != r["git_blob"]: blobbad.append(p)
    if not (p.startswith("engine/rp024/") or p.startswith("reviews/RP-024/")): layout.append(p)
rec("M07", "候補185件の収納先・出典・SHA-256・サイズがM21-1台帳と一致", not mism, f"不一致{len(mism)}")
rec("M08", "Candidate/内の実バイト・サイズが台帳と一致（固定ソース原本と同一）", not bytebad, f"不一致{len(bytebad)}")
rec("M09", "Gitモード（固定ソースのtree＝Storage_Manifest＝M21-2のCandidate tree）が一致", not modebad, f"不一致{len(modebad)} {modebad[:2]}　100755={sum(r['git_mode']=='100755' for r in sm)}件（{[r['main_path'] for r in sm if r['git_mode']=='100755']}）")
rec("M10", "git_blobが固定ソースのblob IDと一致", not blobbad, f"不一致{len(blobbad)}")
rec("M11", "配置が `engine/rp024/` `reviews/RP-024/` のみ（`engine/baselines/` 配下なし）", not layout and not any(r['main_path'].startswith('engine/baselines/') for r in sm), f"範囲外{len(layout)}")
rec("M12", "候補パスの重複なし", len({r["main_path"] for r in sm}) == 185, "")
# --- 2. 一時適用
mt = W + "/main-test"
g("worktree", "add", "--detach", mt, MAIN)
cur = subprocess.run([GIT, "ls-remote", URL, "refs/heads/main"], capture_output=True, text=True).stdout.split()[0]
rec("M13", "現在のmain HEADが固定main（792e9d90…）と同一（変化なし）", cur == MAIN, f"現在 {cur}")
ex = W + "/m212"; os.makedirs(ex)
for p, d in data.items():
    t = os.path.join(ex, p); os.makedirs(os.path.dirname(t), exist_ok=True); open(t, "wb").write(d)
out = subprocess.run([sys.executable, "-B", ex + "/Apply_Candidate.py", mt], capture_output=True, text=True)
rec("M14", "M21-2納品の Apply_Candidate.py で一時worktreeへ適用", out.returncode == 0, (out.stdout + out.stderr).strip()[:200])
tracked = g("ls-files", "-z", cwd=mt).decode().split("\0")[:-1]
stat = g("status", "--porcelain=v1", "-z", "--untracked-files=all", cwd=mt).decode().split("\0")[:-1]
mp = {r["main_path"] for r in sm}
rec("M15", "既存追跡151件が不変（差分なし）、変更は追加185件のみ", len(tracked) == 151 and set(stat) == {"?? " + p for p in mp} and subprocess.run([GIT, "diff", "--quiet"], cwd=mt).returncode == 0, f"追跡{len(tracked)}、status行{len(stat)}")
m20 = [t for t in tracked if t.startswith("engine/baselines/f-sq-n3-20261130/")]
same = all(g("hash-object", t, cwd=mt).decode().strip() == g("rev-parse", f"{MAIN}:{t}").decode().strip() for t in tracked)
rec("M16", "既存151件（M20基準13件を含む）の実体ブロブが固定mainと一致", same and len(m20) == 13, f"M20 {len(m20)}件")
okm = all(((os.stat(os.path.join(mt, r["main_path"])).st_mode & 0o111) != 0) == (r["git_mode"] == "100755") and sha(open(os.path.join(mt, r["main_path"]), "rb").read()) == r["sha256"] for r in sm)
rec("M17", "適用後の185件の実バイト・実行ビットが候補どおり", okm, "")
g("add", "-A", cwd=mt)
idx = g("ls-files", "-s", "-z", cwd=mt).decode().split("\0")[:-1]
im = {x.split("\t", 1)[1]: x.split()[0] for x in idx}
rec("M18", "git add後のindexモードが候補のGitモードと一致（一時worktree内のみ）", all(im[r["main_path"]] == r["git_mode"] for r in sm) and len(idx) == 336, f"index {len(idx)}件")
g("reset", "-q", cwd=mt)
with open(R + "/Checks_Storage.csv", "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "item", "result", "detail"], lineterminator="\n"); w.writeheader(); w.writerows(rows)
for r in rows: print(r["id"], r["result"], r["item"][:60], "|", r["detail"][:110])
print(collections.Counter(r["result"] for r in rows))
print("WORKDIR", W)
