"""Run the original standalone document and exercise its controls in Chromium."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

source=Path(sys.argv[1]).read_text()
checks="""
<script>
const browserReport=document.createElement('pre');
browserReport.id='browser-verification';
try {
    if (sel.options.length!==51) throw new Error('series count');
    for(const name of ['SQ_C12','F_C123','N3_BOTH_C123']) {
        sel.value=name;
        sel.dispatchEvent(new Event('change'));
        met.value='gg_debt';
        met.dispatchEvent(new Event('change'));
        if(table.rows.length!==31||table.rows[30].cells[0].textContent!==fmt(2055))
            throw new Error(name+' table');
        const pixels=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
        if(!pixels.some((v,i)=>i%4===3&&v>0)) throw new Error(name+' canvas');
    }
    browserReport.textContent='PASS Chromium offline: 51 choices, SQ/F/N3 controls, 30-year tables, drawn canvas';
} catch(e) { browserReport.textContent='FAIL '+e.message; }
document.body.append(browserReport);
</script>
"""
with tempfile.TemporaryDirectory() as tmp:
    page=Path(tmp)/"offline.html"
    doc, n=re.subn(r"</body>",lambda _: checks+"</body>",source,count=1,flags=re.I)
    doc=doc if n else doc+checks
    page.write_text(doc)
    output=subprocess.run(["chromium","--headless","--no-sandbox","--disable-gpu",
                           "--disable-background-networking","--no-first-run",
                           "--host-resolver-rules=MAP * ~NOTFOUND",
                           "--disable-dev-shm-usage","--user-data-dir="+tmp+"/profile",
                           "--dump-dom",page.as_uri()],capture_output=True,text=True,check=True,timeout=30)
    seen=re.search(r'<pre id="browser-verification">([^<]+)</pre>',output.stdout)
    assert seen and seen[1].startswith("PASS"),seen[1] if seen else output.stderr[-3000:]
    print(seen[1])
