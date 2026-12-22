"""Record byte hashes directly from the fixed Git objects cited by Claude."""
from pathlib import Path
import csv
import hashlib
import subprocess
import sys

source, work, other, out = map(Path, sys.argv[1:5])
with source.open() as src, out.open("w",newline="") as dest:
    rows=csv.DictReader(src)
    writer=csv.DictWriter(dest,fieldnames=["commit","path","bytes","sha256","check"])
    writer.writeheader()
    for row in rows:
        pin,path=row["commit"],row["path"]
        repo=work if row["tag"]=="wk" else other
        if row["tag"]=="req" and len(sys.argv)>5:
            b=Path(sys.argv[5]).read_bytes()
            actual=subprocess.check_output(["git","hash-object",sys.argv[5]],text=True).strip()
            assert actual=="e869868e60ffe38d63aaa91a606e8484a7565226"
        else:
            b=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])
        assert int(row["bytes"])==len(b)
        writer.writerow(dict(commit=pin,path=path,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),check="FIXED_BLOB"))
