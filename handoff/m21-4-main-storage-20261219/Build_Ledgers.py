from pathlib import Path
from collections import Counter
import csv, hashlib, subprocess
root=Path(__file__).resolve().parent

def git(*args):
    return subprocess.check_output(["git","-C",str(root.parent/"m21/repo"),*args])

def read(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))

def write(p, rows):
    with p.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

claude=root/"claude"
pin="0c860ffa43dc6ea78fe3f2af31c4a92e4bf65aea"
prefix="handoff/claude-m21-3-storage-candidate-check-20261219"
manifest={r["path"]:r for r in read(claude/"Manifest.csv")}
checksums={n:h for h,n in (line.split("  ",1) for line in (claude/"SHA256SUMS.txt").read_text().splitlines())}
entries=git("ls-tree","-r","--name-only","-z",f"{pin}:{prefix}").decode().split("\0")[:-1]
assert len(entries)==90 and set(entries)==set(checksums)|{"SHA256SUMS.txt"}
assert set(entries)==set(manifest)|{"Manifest.csv","SHA256SUMS.txt"}
receipts=[]
for path in entries:
    b=git("cat-file","blob",f"{pin}:{prefix}/{path}")
    sha=hashlib.sha256(b).hexdigest()
    assert b==(claude/path).read_bytes()
    if path in checksums: assert sha==checksums[path],path
    if path in manifest: assert sha==manifest[path]["sha256"] and len(b)==int(manifest[path]["bytes"]),path
    receipts.append(dict(path=path,bytes=len(b),sha256=sha,evidence="MANIFEST_AND_SUMS" if path in manifest else ("SUMS_ONLY" if path in checksums else "FIXED_GIT_BLOB_SELF_RECORD")))
write(root/"handoff/M21_3_Receipts.csv",receipts)
records=[]
m21_1=root.parent/"m21/source/Results/Storage_Inventory.csv"
original=read(m21_1)
assert m21_1.read_bytes()==git("cat-file","blob","dcfe525cb13314b87cbbb111fb47e4d76c8499df:handoff/claude-m21-1-storage-scope-20261219/Results/Storage_Inventory.csv")
for r in original:
    records.append(dict(source_commit=r["source_commit"],source_path=r["source_path"],bytes=r["bytes"],sha256=r["sha256"],retrieval="GitHub fixed commit / git cat-file blob",source="M21-1 Storage_Inventory.csv "+r["id"],basis=r["expected_origin"],m20_match=r["main_m20_ledger_overlap"]))
extra=read(claude/"Results/Native_Extra_Fixed_Requests.csv")
for i,r in enumerate(extra,2):
    records.append(dict(source_commit=r["source_commit"],source_path=r["source_path"],bytes=r["bytes"],sha256=r["sha256"],retrieval="GitHub fixed commit / git cat-file blob",source=f"M21-3 Native_Extra_Fixed_Requests.csv line {i}",basis="M21-3 observed native Git request",m20_match=r["in_main_M20_evidence_Dependencies"]))
assert len(original)==385 and len(extra)==52 and len({(r["source_commit"],r["source_path"]) for r in records})==len(records)==437
assert len({r["source_commit"] for r in extra})==21
assert sum(r["in_main_M20_evidence_Dependencies"].startswith("はい") for r in extra)==33
write(root/"storage/Fixed_Dependencies.csv",records)
print("M21-3 90 files received, integrated ledger 437 unique commit:path (385+52), additional 33 M20 + 19 outside both")
