import json,re,sys
from pathlib import Path
import pandas as pd
from math import isclose
fixed,out=map(Path,sys.argv[1:])
a=pd.concat([pd.read_csv(fixed/'Annual.csv'),*[pd.read_csv(p) for p in sorted(out.glob('*_Annual.csv'))]],ignore_index=True)
a.to_csv(out/'Annual.csv',index=False)
payload=a.to_json(orient='records',double_precision=15)
html,n=re.subn(r'const data=.*?;\n',lambda _:'const data='+payload+';\n',(fixed/'Comparison_Standalone.html').read_text(),count=1)
assert n==1
html=html.replace('<h1>SPE 限定政策比較</h1>','<h1>SPE 限定政策比較</h1><p>医療控除46%／59%は標本由来の課税仕入比率を使った診断。既存補てんは維持し、転嫁と正の還付は実行していない。</p>')
(out/'Comparison_Standalone.html').write_text(html)
for j,c in zip(json.loads(payload),pd.read_csv(out/'Annual.csv').to_dict('records'),strict=True):
    for k,v in j.items():
        z=c[k]
        assert (v is None and pd.isna(z)) or v==z or (isinstance(v,(int,float)) and isclose(v,z,rel_tol=1e-12,abs_tol=1e-12))
print('HTML/CSV rows',len(a))
