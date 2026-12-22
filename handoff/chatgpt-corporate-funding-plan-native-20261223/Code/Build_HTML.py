"""Append completed corporate funding paths to the offline comparison."""
import base64
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import sys

POLICIES={"SQ":"SQ","F":"F","N3":"N3 共通個人税","BOTH":"N3 置換100% 1.0"}
CONTROL={
    **{"EF_"+k:"対外金融観測 "+v for k,v in POLICIES.items()},
    **{"RF_"+k:"ROW人工・現金 "+v for k,v in POLICIES.items()},
    "RF_KIND":"ROW人工・現物 N3 置換100%",
    "RF_BOTH_08":"ROW人工・現金 N3 置換100% 0.8",
    "RF_BOTH_09":"ROW人工・現金 N3 置換100% 0.9",
    "RF_BOTH_5":"ROW人工・現金 N3 置換100% 希望5兆円",
    "RF_BOTH_30":"ROW人工・現金 N3 置換100% 希望30兆円",
}
LABELS={
    **{"CP_"+k:"企業資金計画・ROWなし "+v for k,v in POLICIES.items()},
    **{"CP_ROW_"+k:"企業資金計画・現金15 "+v for k,v in POLICIES.items()},
    "CP_KIND":"企業資金計画・現物15 N3 置換100%",
    "CP_ROW_08":"企業資金計画・現金15 N3 置換100% 0.8",
    "CP_ROW_09":"企業資金計画・現金15 N3 置換100% 0.9",
    "CP_ROW_5":"企業資金計画・現金5 N3 置換100%",
    "CP_ROW_30":"企業資金計画・現金30 N3 置換100%",
}
NAMES={
    "operating_floor":"企業運転資金床","opening_discretionary":"企業期首の利用可能預金",
    "investment_self_funds":"投資可能自己資金","operating_cash":"当年試行営業現金",
    "contract_commitments":"元本返済等の先行支出","expected_operating_cash_lagged":"前期営業現金の参考期待",
    "bop_ca_financed":"BOP自動補填",
}


def build(source, annual, output):
    prior=source.read_text(encoding="utf-8")
    old=re.search(r"const packed='([^']+)'",prior)[1]
    export=re.search(r"data.push\(\.\.\.(\[.*?\])\);",prior)[1]
    row=re.search(r"const rowContractsPacked='([^']+)'",prior)[1]
    def unpack(value):
        return json.loads(gzip.decompress(base64.b64decode(value)))
    fixed=[*unpack(old),*json.loads(export),*unpack(row)]
    assert len(fixed)==3450
    data=[]
    with annual.open(newline="",encoding="utf-8") as f:
        for entry in csv.DictReader(f):
            name,reference=entry.pop("case"),entry.pop("reference")
            nums={k:float(v) if v else None for k,v in entry.items()}
            nums["year"]=int(nums["year"])
            data.append(dict(series=LABELS[name],comparator=CONTROL[reference],
                             origin="CORPORATE_FUNDING_LIMITED",**nums))
    assert set(Counter(r["series"] for r in data).values())=={30}
    packed=base64.b64encode(gzip.compress(json.dumps(data,ensure_ascii=False,allow_nan=False,
        separators=(",",":")).encode(),mtime=0)).decode()
    script=(f"const corporatePacked='{packed}';\n"
            "const corporateBytes=Uint8Array.from(atob(corporatePacked),x=>x.charCodeAt(0));\n"
            "data.push(...await new Response(new Blob([corporateBytes]).stream()"
            ".pipeThrough(new DecompressionStream('gzip'))).json());\n")
    page=prior.replace("const sel=document",script+"const sel=document")
    anchor="for(const k of [...new Set"
    page=page.replace(anchor,"Object.assign(names,"+json.dumps(NAMES,ensure_ascii=False)+");\n"+anchor)
    page=page.replace("</header>","<p>企業資金計画の追加系列は既存の信用審査を使った限定実計算。各対照は同じ政策・ROW条件の固定経路です。</p></header>")
    assert all(block in page for block in (old,export,row))
    assert unpack(packed)==data
    output.write_text(page,encoding="utf-8")
    print(f"PASS 115 fixed series / 3450 rows unchanged; {len(data)} new CSV rows verified")


if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
