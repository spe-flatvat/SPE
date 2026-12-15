"""For each fixed Commit/folder: read Manifest.csv (and SHA256SUMS.txt if any) and compare with real Git blobs."""
import csv, hashlib, io, subprocess, sys
from pathlib import Path
REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
T = [("B3", "a2a1e5956041482a1c015b6623b063c78bd98061", "handoff/rp024-b3-integration-20261215"),
     ("B4", "b9c91d3b354b12be2add6edb8fc0ccda21839a04", "handoff/rp024-b4-social-security-transmission-20261215"),
     ("B5", "3882c496f26dd960acae2efb4d21e9fa03bc1b68", "handoff/rp024-b5-income-wage-contribution-20261215"),
     ("B6", "a05a0ef9d95704f1db24a722f8cca7f39eb9fcaf", "handoff/rp024-b6-capital-labor-capacity-20261215"),
     ("B7", "e8ed0305d93bd15107751a75e82eedd354930a4c", "handoff/rp024-b7-price-nominal-real-gdp-20261215"),
     ("B8", "754637a40389c55b383647100efda3cd79848ad5", "handoff/rp024-b8-economic-fiscal-resilience-20261215"),
     ("B9", "9ce5e961a153a96f6ee30fc6cec694d63d44e377", "handoff/rp024-b9-integrated-full-series-20261216"),
     ("B3独立検算(Claude)", "9e085cf729a5f9c2e3ca98133f2f81f3b0af3a43", "handoff/claude-rp024-b3-independent-check-20261215")]
def git(*a): return subprocess.check_output(["git", "-C", str(REPO), *a])
out = []
for name, c, d in T:
    try:
        files = [l for l in git("ls-tree", "-r", "--name-only", c, "--", d).decode().splitlines()]
    except subprocess.CalledProcessError:
        out.append((name, c, "COMMIT_MISSING", 0, 0, 0, 0)); print(name, "commit missing"); continue
    listed = {}
    for mf in ("Manifest.csv", "SHA256SUMS.txt"):
        p = f"{d}/{mf}"
        if p in files:
            txt = git("cat-file", "blob", f"{c}:{p}").decode()
            if mf.endswith(".csv"):
                for r in csv.DictReader(io.StringIO(txt)):
                    k = r.get("path") or r.get("file"); listed.setdefault(k, {})["csv"] = (r.get("sha256"), int(r["bytes"]) if r.get("bytes") else None)
            else:
                for l in txt.splitlines():
                    if l.strip():
                        h, k = l.split(None, 1); listed.setdefault(k.strip().lstrip("*"), {})["sums"] = (h, None)
    ok = bad = miss = 0
    for k, v in listed.items():
        pth = f"{d}/{k}" if not k.startswith("handoff/") else k
        try:
            b = git("cat-file", "blob", f"{c}:{pth}")
        except subprocess.CalledProcessError:
            miss += 1; continue
        h = hashlib.sha256(b).hexdigest()
        for kind, (hh, nn) in v.items():
            if h == hh and (nn is None or nn == len(b)): ok += 1
            else: bad += 1
    unlisted = [f.split("/", 3)[-1] for f in files if f.split(d + "/", 1)[-1] not in listed]
    out.append((name, c, "OK" if bad == 0 and miss == 0 else "NG", len(files), ok, bad, miss, ";".join(unlisted)))
    print(name, c[:8], "files", len(files), "checks ok", ok, "bad", bad, "missing", miss, "unlisted", unlisted)
with open(OUT / "Folder_Manifest_Verification.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["reference", "commit", "status", "files_in_folder", "checks_ok", "checks_bad", "listed_but_missing", "files_not_in_ledger"]); w.writerows(out)
