import hashlib
import io
from pathlib import Path
import subprocess
import pandas as pd

ref="6d2253af10a713874624885e3d1b739a45c0f130"
prefix="handoff/claude-post-m24-d-series-symmetry-20261228"
manifest=pd.read_csv(Path("d-fixed")/prefix/"Manifest.csv").set_index("path")
fields={
    "Cash_Annual":["payables_close","ext_claims_close"],
    "Volume_Measure_Annual":["gdp_nominal","real_gdp_constant_price","market_consumption_nominal"],
    "Credit_Annual":["approved_nfc","loans_nfc_close"],
    "Native_Government_Cash":["deposits_close","payables_close"],
    "ROW_Funding":["hh_issue","nfc_issue","fin_issue","row_cash_receipt"],
    "Government_Market":["offer","fin_actual","unraised"],
}
rows=[]
for table,cols in fields.items():
    data={}
    for tag in ("OFF_GM_CP_P_SQ","CTLF_GM_CP_P_SQ","CTLS_GM_CP_P_SQ"):
        path=f"Raw/{tag}/{table}.csv"
        payload=subprocess.check_output(["git","-C","spe","show",f"{ref}:{prefix}/{path}"])
        sha=hashlib.sha256(payload).hexdigest()
        m=manifest.loc[path]
        assert (len(payload),sha)==(m.bytes,m.sha256)
        d=pd.read_csv(io.BytesIO(payload))
        index=["year","account"] if table=="Native_Government_Cash" else ["year"]
        data[tag]=(d.groupby(index)[cols].sum(min_count=1),len(d),sha)
    baseline,n0,h0=data["OFF_GM_CP_P_SQ"]
    for tag,(alt,n,h) in data.items():
        if tag.startswith("OFF"):
            continue
        for col in cols:
            delta=(baseline[col]-alt[col]).abs()
            rows.append((tag,table,col,n0,n,delta.count(),delta.max(),h0,h))
pd.DataFrame(rows,columns=["case","table","field","baseline_rows","control_rows","matched_rows","max_abs_difference","baseline_sha256","control_sha256"]).to_csv("d-stage-b/D_Label_Controls.csv",index=False)
