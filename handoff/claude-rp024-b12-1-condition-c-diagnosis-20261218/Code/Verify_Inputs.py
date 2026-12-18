"""Input_Receipts.csv の各入力が固定Commitのblobと実バイト一致するか検査（SHA-256とサイズ）。
使い方: python3 -I Verify_Inputs.py <gitリポジトリ> <Input_Receipts.csv> <出力CSV>"""
import subprocess, sys, hashlib, csv
REPO, REC, OUT = sys.argv[1:4]
MAP = {
 "T5": ("15845e17ac8a7af3274d75662b5246eadc05a52d", "handoff/rp024-b11-5-corrected-integration-20261218/"),
 "B105": ("e841d10f4fe7cec66b3bd996be29101a9c3ab445", "handoff/rp024-b10-5-integrated-full-series-20261216/"),
 "B112": ("a590a95ce94869bcc0b5464014f6e32b1f08e4df", "handoff/rp024-b11-2-capital-sensitivity-20261217/"),
 "B113": ("8e3ac9bd030403e68df8d290a34cbf175df55be1", "handoff/rp024-b11-3-capital-reproduction-20261217/"),
 "Tfix": ("3357cf16337a575635fbfd8dbcb4204b20fb874e", "handoff/rp024-b11-4-integrated-full-series-20261218/"),
 "B9": ("9ce5e961a153a96f6ee30fc6cec694d63d44e377", "handoff/rp024-b9-integrated-full-series-20261216/"),
 "GD": ("d00008405a6d0f133a56aed5e5765ba052951100", "handoff/claude-rp024-gdp-structure-diagnosis-20261215/"),
 "b111": ("36969610f527a84b3f754653bf37cdfd99d9ac14", "handoff/rp024-b11-1-capital-evidence-20261217/"),
}
rows = list(csv.DictReader(open(REC, encoding="utf-8")))
out, bad = [], 0
for r in rows:
    k, rel = r["root_relative"].split("/", 1)
    c, base = MAP[k]
    try:
        b = subprocess.run(["git", "-C", REPO, "show", f"{c}:{base}{rel}"], capture_output=True, check=True).stdout
        ok = hashlib.sha256(b).hexdigest() == r["sha256"] and len(b) == int(r["size"])
        out.append(dict(file=r["root_relative"], commit=c, git_path=base + rel, size=len(b), sha256_git=hashlib.sha256(b).hexdigest(), sha256_used=r["sha256"], match=ok))
    except subprocess.CalledProcessError:
        ok = False; out.append(dict(file=r["root_relative"], commit=c, git_path=base + rel, size="", sha256_git="", sha256_used=r["sha256"], match=False))
    bad += (not ok)
w = csv.DictWriter(open(OUT, "w", newline="", encoding="utf-8"), fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print(len(out) - bad, "/", len(out), "inputs match the pinned commit blobs")
