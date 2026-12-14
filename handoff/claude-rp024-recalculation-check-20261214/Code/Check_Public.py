"""Check public/data.json and index.html against Annual.csv. Usage: python3 -I Check_Public.py DELIVERED_DIR OUT_JSON"""
import csv, json, re, sys
from pathlib import Path
D=Path(sys.argv[1]); out=[]
def rec(i,d,ok,det=""): out.append(dict(id=i,desc=d,result="PASS" if ok else "FAIL",detail=det)); print(i,"PASS" if ok else "FAIL",d,"|",det)
data=json.loads((D/"public/data.json").read_text()); cols=data["columns"]
A={ (r["condition"],r["path"],r["risk_case"],r["policy"],r["year"]):r for r in csv.DictReader(open(D/"Annual.csv",encoding="utf-8")) if r["scenario"]=="candidate"}
bad=0; maxd=0.0; nconv=0
for row in data["rows"]:
    d=dict(zip(cols,row)); k=(d["condition"],d["path"],d["risk_case"],d["policy"],str(d["year"])); a=A[k]
    for c in cols[5:]:
        if c=="resolution_converged":
            if (a[c]=="True")!=d[c]: bad+=1
            continue
        v=a[c]
        if v=="" :
            if d[c] is not None: bad+=1
            continue
        x=abs(float(v)-d[c]); maxd=max(maxd,x)
        if x>1e-9: bad+=1
    if not d["resolution_converged"]: nconv+=1
rec("P01","data.json 1080行×18値がAnnual.csv(candidate)と一致(浮動小数点同値、未収束フラグ含む)",bad==0 and len(data["rows"])==1080,f"mismatch={bad}, max abs={maxd:.2e}")
rec("P02","data.json の未収束行は60(2系列×30年)",nconv==60,str(nconv))
html=(D/"public/index.html").read_text(encoding="utf-8")
m=re.search(r'<script[^>]*>([\s\S]*?)</script>',html); emb=json.loads(m.group(1))
rec("P03","index.html 埋込JSONがdata.jsonと同一",emb==data)
ext=re.findall(r'(?:src|href)="(https?://[^"]+)"',html); rec("P04","index.html が外部スクリプト・外部CSS・外部画像を読み込まない(外部リンクは出典への href のみ)",not re.search(r'<script[^>]+src=|<link[^>]+href="https?:|<img[^>]+src="https?:',html),str(ext))
need=["事前計算","再計算機能はありません","N/A","条件付き","未収束","代理値","R4は実装保留","N・C3はN/A","30%は税収規模の再検討基準","社会保険料を別掲"]
miss=[n for n in need if n not in html]; rec("P05","必須の注記文言が index.html に存在",not miss,str(miss))
units={k:v[1] for k,v in data["metrics"].items()}
exp={"real_gdp_trn":"実質兆円","nominal_gdp_trn":"名目兆円","tax_revenue_trn":"名目兆円","tax_ratio_pct":"%","social_contributions":"名目兆円","gg_pb":"名目兆円","central_debt":"名目兆円","central_uncovered_need":"名目兆円","consumption_real_trn":"実質兆円","investment_real_trn":"実質兆円","backlog_real_trn":"実質兆円","public_reconstruction_nominal_trn":"名目兆円"}
rec("P06","指標の単位(実質/名目/%)が変数名の定義と整合",all(units[k]==v for k,v in exp.items()) and all(units[f"q{i}_cash_per_household"]=="円／世帯" for i in range(1,6)))
rec("P07","version/policy_source/model_source が Settings.json の request/policy/integrated と一致",(data["version"],data["policy_source"],data["model_source"])==(json.load(open(D/"Settings.json"))["request_commit"],json.load(open(D/"Settings.json"))["policy_commit"],json.load(open(D/"Settings.json"))["integrated_commit"]))
# household cash proxy: unit check (yen per household ~ 1e6-1e7)
q=[d for d in (dict(zip(cols,r)) for r in data["rows"]) if d["year"]==2026 and d["policy"]=="SQ"][0]
rec("P08","2026年SQ 第1〜5五分位の可処分現金代理値が単調増加(円/世帯)",all(q[f"q{i}_cash_per_household"]<q[f"q{i+1}_cash_per_household"] for i in range(1,5)),str([round(q[f'q{i}_cash_per_household']) for i in range(1,6)]))
Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=1))
