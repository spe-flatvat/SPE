#!/usr/bin/env python3
"""代表実行が台帳外の固定ファイルを要求して止まった場合に限り、ログのURL（固定commit/path）から
固定SHAのGit原本を取得してキャッシュへ置き、取得事実を Discovered_Dependencies.csv に追記する。
usage: Resolve_Missing.py <cache> <bare> <log...> --record <csv>   戻り値 0=1件以上解決, 1=解決対象なし"""
import sys, re, subprocess, hashlib, csv, os
GIT = "/usr/bin/git"; URL = "https://github.com/spe-flatvat/SPE"
a = sys.argv[1:]; i = a.index("--record"); rec = a[i + 1]; cache, bare = a[0], a[1]; logs = a[2:i]
pat = re.compile(r"raw\.githubusercontent\.com/spe-flatvat/SPE/([0-9a-f]{40})/([^'\s\"]+)")
need = {}
for l in logs:
    for m in pat.finditer(open(l, errors="replace").read()):
        need[(m[1], m[2])] = l
new = 0
for (c, p), src in sorted(need.items()):
    t = os.path.join(cache, c, p)
    if os.path.exists(t): continue
    if subprocess.run([GIT, "-C", bare, "cat-file", "-e", c + "^{commit}"], capture_output=True).returncode:
        subprocess.run([GIT, "-C", bare, "fetch", "--no-tags", "-q", "--depth", "1", URL, f"{c}:refs/heads/d_{c[:12]}"], check=True)
    d = subprocess.run([GIT, "-C", bare, "cat-file", "blob", f"{c}:{p}"], capture_output=True, check=True).stdout
    os.makedirs(os.path.dirname(t), exist_ok=True); open(t, "wb").write(d)
    first = not os.path.exists(rec)
    with open(rec, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if first: w.writerow(["source_commit", "source_path", "bytes", "sha256", "requested_in_log"])
        w.writerow([c, p, len(d), hashlib.sha256(d).hexdigest(), os.path.basename(os.path.dirname(src))[:60]])
    print("resolved", c[:8], p, len(d)); new += 1
sys.exit(0 if new else 1)
