"""Create the B11-5 offline comparison page from the fixed GitHub handoff."""
import argparse
from base64 import b64encode
import gzip
import hashlib
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixed", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.fixed
    sums = dict(reversed(line.split(maxsplit=1)) for line in (root/"SHA256SUMS.txt").read_text().splitlines())

    def read(name):
        raw = (root/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sums[name], name
        return raw

    src = read("Comparison.html").decode()
    pattern = r'<script src="(Data_[\w]+\.js)"></script>'
    names = re.findall(pattern, src)
    assert len(names) == len(set(names)) == 21
    dataset = {}
    for name in names:
        script = read(name).decode()
        route, mode, payload = re.fullmatch(r'SPE\["([^"]+)"\]\["([^"]+)"\]=(.*);\s*', script).groups()
        dataset.setdefault(route, {})[mode] = json.loads(payload)
    payload = json.dumps(dataset, ensure_ascii=False, separators=(",",":"), allow_nan=False).encode()
    packed = b64encode(gzip.compress(payload,mtime=0)).decode()
    embedded = f'<script id="offline-data" type="application/octet-stream">{packed}</script>'
    src = re.sub(r'<script>const SPE=.*?</script>\s*(?:'+pattern+r'\s*)+', lambda _:embedded+"\n", src, count=1)
    assert not re.search(pattern,src)
    src = src.replace("<head>", """<head>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'">""",1)
    src = src.replace("B11-5 納入方式比較</title>","B11-5 納入方式比較（単体版）</title>")
    src = src.replace("<script>\n\"use strict\";", """<script>
(async () => {
"use strict";
const compressed=Uint8Array.from(atob(document.getElementById("offline-data").textContent),c=>c.charCodeAt(0));
const SPE=await new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip"))).json();""",1)
    for name in ("Series_Summary.csv","Provenance.csv","Report.md"):
        mime="text/csv" if name.endswith(".csv") else "text/markdown"
        url=f"data:{mime};charset=utf-8;base64,"+b64encode(read(name)).decode()
        src=src.replace(f'href="{name}"',f'href="{url}" download="{name}"')
    src=src.replace("表示系列の年次CSV","表示用指標の年次CSV（絶対値）")
    old='  el("csv").href=shown?"Annual/"+route+"__"+mode+"__"+risk+".csv":"Provenance.csv";'
    assert src.count(old)==1
    src=src.replace(old,r'''  const exportLink=el("csv");
  const exportRows=data.filter(r=>r[2]===risk);
  exportLink.hidden=!exportRows.length;
  if(exportRows.length){
    const header=["condition","path","risk_case","policy","year","converged",...metrics];
    const csv=[header,...exportRows].map(r=>r.map(v=>v==null?"":String(v)).join(",")).join("\r\n")+"\r\n";
    exportLink.href="data:text/csv;charset=utf-8,"+encodeURIComponent(csv);
    exportLink.download=route+"__"+mode+"__"+risk+"__Display.csv";
  } else exportLink.removeAttribute("href");''')
    end=src.rfind("</script>")
    assert end!=-1
    src=src[:end]+'''})().catch(error=>{
  document.getElementById("status").hidden=false;
  document.getElementById("status").textContent="単体版データを展開できませんでした。";
  throw error;
});
'''+src[end:]
    assert "const SPE=await" in src and "connect-src 'none'" in src
    args.output.write_text(src,encoding="utf-8")
    print(json.dumps(dict(source_assets=len(names),data_bytes=len(payload),html_bytes=args.output.stat().st_size,
                          sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))


if __name__=="__main__":
    main()
