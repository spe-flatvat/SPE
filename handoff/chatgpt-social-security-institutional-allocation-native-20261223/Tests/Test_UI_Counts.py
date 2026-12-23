"""Check fixed and appended series counts in the actual standalone data loader."""
from pathlib import Path
import subprocess
import sys
import tempfile

prefix=Path(sys.argv[1]).read_text().split("<script>",1)[1].split("const sel=document",1)[0]
new=int(sys.argv[2])
check=f'''
 const old=data.filter(r=>r.origin!=="SS_INSTITUTION_NATIVE");
 const added=data.filter(r=>r.origin==="SS_INSTITUTION_NATIVE");
 const count=x=>[new Set(x.map(r=>r.series)).size,x.length];
 const assert=require("node:assert/strict");
 assert.deepEqual(count(old),[157,4710]);
 assert.deepEqual(count(added),[{new},{30*new}]);
 const run=new Map();
 for(const r of added){{
    assert(old.some(o=>o.series===r.comparator));
    if(!run.has(r.series))run.set(r.series,[]);
    run.get(r.series).push(r.year);
 }}
 for(const ys of run.values())assert.deepEqual(ys,Array.from({{length:30}},(_,i)=>2026+i));
 console.log("PASS fixed and new series / rows",...count(old),...count(added));
 }})().catch(e=>{{console.error(e);process.exitCode=1;}});
'''
with tempfile.TemporaryDirectory() as directory:
    script=Path(directory)/"count.cjs"
    script.write_text(prefix+check)
    subprocess.run(["node",script],check=True)
