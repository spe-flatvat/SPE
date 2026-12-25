"""Build the M24e viewer.  Build_UI_M24e.py OUT_HTML OUT_JSON (from the delivery root).  Source: the fixed M24c delivery next to this folder (e2f7fa73).
Existing cases and default views stay unchanged; 13 M24e runs are added as diagnostic cases plus one section.  No interpolation."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent; old = root.parent / "claude-m24c-f-taxbase-source-integration-20261225"
base = json.loads((old / "Results/UI_Data_M24c.json").read_text(encoding="utf-8")); keys = [k for k in base["metrics"] if not k.startswith("m20_")]
def cl(v): return None if v is None or pd.isna(v) or math.isinf(float(v)) else float(v)
cfg = pd.read_csv(root / "Config/Cases.csv").set_index("case"); A = pd.read_csv(root / "Data/Annual_Comparison_M24e.csv"); E = pd.read_csv(root / "Data/Common_Base_Tax_Effect_M24e.csv")
ids = list(dict.fromkeys(E.case)); cases = list(base["cases"])
for c in ids:
    d = A[A.case == c].sort_values("year"); r = cfg.loc[c]
    cases.append(dict(id="M24e_" + c, label="限定候補：" + r.label, diagnostic=True, policy=r.policy, scenario="共通課税ベース分離（限定候補・未採用）", last=int(d.year.max()), stop=None, status="M24e限定候補・独立検算未了",
        assumption="産業連関表2020年の家計支出による統計分類シェア（全年一定）。OBSERVED_BASEではない。既定OFF", model="M22累積統合 + M24e 共通課税ベース分離（既定OFF）", commit="（M24e納品Commit）", date="2026-12-25",
        annual=[dict(year=int(x.year), **{k: cl(getattr(x, k, None)) for k in keys}) for x in d.itertuples()], engine="M22", cond="C", path="NEGATIVE_M05" if r.profile.startswith("M05") else "STAGNATION_0", law=True))
num = [c for c in E.columns if c not in ("case", "baseline", "policy", "variant", "year")]
cum = E.groupby("case")[num].sum(); data = dict(base)
data.update(schema=8, model=base["model"] + " + 共通課税ベース分離（M24e）", cases=cases, common_year=[dict(case=r["case"], year=int(r["year"]), **{k: cl(r[k]) for k in num}) for r in E.to_dict("records")],
    common_cum=[dict(case=c, label=cfg.loc[c].label, **{k: cl(cum.loc[c, k]) for k in ("difference", "static_adjustment", "endogenous_gross_effect", "new_net_payable")}) for c in ids],
    common_state=pd.read_csv(root / "Basis/State_Table_M24e.csv").fillna("").to_dict("records"))
n = [c["id"] for c in cases]; assert len(n) == len(set(n))
Path(sys.argv[2]).write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf-8")
src = (old / "UI/Comparison_M24c_Standalone.html").read_text(encoding="utf-8"); k = '<section><details><summary>税率の区別'; st = src[src.index(k):src.index('<section><details id="basebox">')]
t = (root / "Code/Comparison_M24e.template.html").read_text(encoding="utf-8"); assert t.count("/*PAYLOAD*/") == 1
t = t[:t.index(k)] + st + t[t.index('<section><details id="commonbox">'):]
Path(sys.argv[1]).write_text(t.replace("/*PAYLOAD*/", json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")), encoding="utf-8"); print(len(cases), "cases", len(ids), "new")
