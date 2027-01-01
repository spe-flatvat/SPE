"""Resolve already-preserved bytes, and stage fresh CSVs by exact content."""
import csv
import hashlib
import os
from pathlib import Path


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows, names):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, names)
        w.writeheader()
        w.writerows(rows)


def main():
    delivery = Path("delivery")
    old = Path("../m25f/delivery")
    prefix = "handoff/chatgpt-m25f-independent-verification-20270101/"
    cal = "handoff/claude-m25f-housing-cash-cost-20270102/"
    source = {}
    for r in read(old/"Raw_Reuse.csv"):
        source.setdefault((r["bytes"],r["sha256"]),(r["source_commit"],r["source_path"]))
    previous=Path("../m25cal/delivery")
    for r in read(previous/"Raw_Reuse.csv"):
        source.setdefault((r["bytes"],r["sha256"]),(r["source_commit"],r["source_path"]))
    for r in read(previous/"Raw_Transfer.csv"):
        source.setdefault((r["bytes"],r["sha256"]),("be3c7c9cf9070a9fccf06a963e5021da6f9e5046","handoff/chatgpt-m25f-cal-independent-20270102/"+r["path"]))
    for p,ref,pre in [(old/"Raw_Transfer.csv","f84a94ef9c45144893dc8e9f65a509d9e53315b2",prefix),
                      (Path("fixed/Manifest.csv"),"b37a1c501dbd2e2af0c27acedc6cfda52ad08c50",cal)]:
        for r in read(p):
            if r["path"].startswith("raw/"):
                source.setdefault((r["bytes"],r["sha256"]),(ref,pre+r["path"]))
    for label,ref,dir_ in [
        ("SP","c77d209bc1ff56d109cbda071a2091bc7f72fa8d","imputed-rent"),
        ("HS","246be8c8083c49f32e536e84c64ad5be2b1a6e26","housing-scope"),
    ]:
        for r in read(Path(f"inputs/{label}_Manifest.csv")):
            if r["path"].startswith("raw/"):
                source.setdefault((r["bytes"],r["sha256"]),(ref,f"handoff/claude-m25f-{dir_}-20270102/"+r["path"]))
    finished = {row.split()[0] for log in ("Execution.log","OFF_Execution.log")
                for row in (delivery/log).read_text().splitlines() if " exit=" in row}
    rows, reuse, transfer = [], [], []
    for case in sorted(Path("run/runs").glob("X_*")):
        tag=case.name[2:]
        if tag not in finished:
            continue
        files=sorted(case.glob("*.csv"))
        if (case/"stage/Manifest.csv").is_file():
            files.append(case/"stage/Manifest.csv")
        for file in files:
            b=file.read_bytes()
            path=Path("raw",tag,file.relative_to(case))
            found=source.get((str(len(b)),hashlib.sha256(b).hexdigest()))
            row=dict(path=path.as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),
                     git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
            rows.append(row)
            if found:
                reuse.append(dict(**row,source_commit=found[0],source_path=found[1]))
            else:
                out=delivery/path
                out.parent.mkdir(parents=True,exist_ok=True)
                if not out.exists():
                    os.link(file,out)
                assert out.read_bytes()==b
                transfer.append(row)
    columns=["path","bytes","sha256","git_blob"]
    write(delivery/"Raw_Index.csv",rows,columns)
    write(delivery/"Raw_Reuse.csv",reuse,columns+["source_commit","source_path"])
    write(delivery/"Raw_Transfer.csv",transfer,columns)
    print("Generated",len(rows),sum(r["bytes"] for r in rows),"Reused",len(reuse),"New",len(transfer))


if __name__=="__main__":
    main()
