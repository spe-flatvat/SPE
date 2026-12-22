"""Append converged native diagnostics to the fixed offline comparison."""
import base64
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import sys

source, annual, output = map(Path, sys.argv[1:])
page = source.read_text(encoding="utf-8")
def payload(name):
    return json.loads(gzip.decompress(base64.b64decode(re.search(
        rf"const {name}='([^']+)'",page)[1])))

old = [*payload("packed"),*payload("rowContractsPacked"),*payload("corporatePacked"),
       *json.loads(re.search(r"data.push\(\.\.\.(\[.*?\])\);",page)[1])]
assert len(old) == 3840 and len({r["series"] if isinstance(r,dict) else r[0] for r in old}) == 128
controls = {"WC_OFF", "WC_REPEAT", "WC_BRIDGE", "WC_EXPECT", "WC_KIND_BRIDGE"}
policy = {"SQ":"SQ","F":"F","N3":"N3 共通個人税","BOTH":"N3 置換100% 1.0"}
cf = {"KIND":"現物15 N3 置換100%", "ROW_08":"現金15 N3 置換100% 0.8",
      "ROW_09":"現金15 N3 置換100% 0.9","ROW_5":"現金5 N3 置換100%",
      "ROW_30":"現金30 N3 置換100%"}
labels = {**{k:"ROWなし "+v for k,v in policy.items()},
          **{"ROW_"+k:"現金15 "+v for k,v in policy.items()}, **cf}
data=[]
with annual.open(newline="",encoding="utf-8") as f:
    for entry in csv.DictReader(f):
        name=entry.pop("case")
        entry.pop("reference")
        if name in controls: continue
        label=labels[name.removeprefix("WC_")]
        vals={k:float(v) if v else None for k,v in entry.items()}
        vals["year"]=int(vals["year"])
        data.append(dict(series="運転資金・期首申請 "+label,comparator="企業資金計画・"+label,
                         origin="NATIVE_OPENING_APPLICATION_LAST",**vals))
assert data and set(Counter(r["series"] for r in data).values())=={30}
packed=base64.b64encode(gzip.compress(json.dumps(data,ensure_ascii=False,allow_nan=False,
    separators=(",",":")).encode(),mtime=0)).decode()
script=(f"const workingCapPacked='{packed}';\n"
        "const workingCapBytes=Uint8Array.from(atob(workingCapPacked),x=>x.charCodeAt(0));\n"
        "data.push(...await new Response(new Blob([workingCapBytes]).stream()"
        ".pipeThrough(new DecompressionStream('gzip'))).json());\n")
anchor="const sel=document"
assert page.count(anchor)==1
page=page.replace(anchor,script+anchor)
page=page.replace(".origin==='CAPITAL_SCOPE_NATIVE'?",".origin==='NATIVE_OPENING_APPLICATION_LAST'?'新規｜':data.find(r=>r.series===p).origin==='CAPITAL_SCOPE_NATIVE'?")
metric_anchor="for(const k of [...new Set"
names={"opening_application_effective":"企業の信用申請（期首）",
       "expected_operating_cash":"期首期待営業現金","realised_operating_cash":"確定営業現金",
       "operating_cash_forecast_error":"営業現金の期待誤差",
       "accrual_profit_after_current_tax":"当期法人税後の発生利益","internal_funds":"モデル内部資金 IF",
       "accepted_cash_gap":"確定営業現金ギャップ","opening_planned_investment":"期首計画投資",
       "unidentified_after_known_coupon":"取引分解後の未同定残余"}
page=page.replace(metric_anchor,"Object.assign(names,"+json.dumps(names,ensure_ascii=False)+");\n"+metric_anchor)
caption="<p>運転資金の追加系列は、前年確定営業現金による期首申請の人工診断です。既存の認可・履行条件で比較します。</p>"
page=page.replace("</header>",caption+"</header>")
assert payload("workingCapPacked")==data
output.write_text(page,encoding="utf-8")
print("PASS 128 fixed series / 3840 rows and",len(data),"new CSV rows")
