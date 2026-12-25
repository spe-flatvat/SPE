"""Build the M24c viewer from the M24b viewer data.  Usage: Build_UI_M24c.py OUT_HTML OUT_JSON (paths relative to the delivery root).
Inputs: UI/Source_M24b/UI_Data_M24b.json (101 cases + rebate ledger), UI/Source_M24b/Comparison_M24b_Standalone.html (static tables),
Data/Annual_Comparison_M24c.csv, Data/Education_UpperBound_Effect_M24c.csv, Basis/TaxBase_Ledger_Correspondence_M24c.csv, Config/Cases.csv.
Existing cases and default views unchanged; the two education upper-bound runs are added as diagnostic cases and as a separate table (no interpolation)."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
out_html, out_json = map(Path, sys.argv[1:3])
base = json.loads((root / "UI/Source_M24b/UI_Data_M24b.json").read_text(encoding="utf-8"))
metric_keys = [k for k in base["metrics"] if not k.startswith("m20_")]
def clean(v):
    try: return None if (v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))) else float(v)
    except Exception: return None
cases = list(base["cases"]); lab = {r.case: r.label for r in pd.read_csv(root / "Config/Cases.csv").itertuples()}
m = pd.read_csv(root / "Data/Annual_Comparison_M24c.csv")
for cid in ("C24E0", "C24EM"):
    d = m[m.case == cid].sort_values("year"); g = d.profile.iloc[0].split("_")[0]
    ann = [dict(year=int(r.year), **{k: clean(getattr(r, k, None)) for k in metric_keys}) for r in d.itertuples()]
    cases.append(dict(id="M24c_" + cid, label="診断：" + lab[cid], diagnostic=True, policy="F", scenario="F広基化 教育上限診断（候補・未採用）", last=int(d.year.max()), stop=None,
                      status="M24c診断候補・独立検算未了", assumption="教育サービス総額（SNA付表12）を上限として家計消費ベースの観測シェア2.532%で切り出した診断。課税標準ではない。既定OFF",
                      model="M22累積統合 + M24c 観測シェア入力アダプタ（既定OFF）", commit="（M24c納品Commit）", date="2026-12-25", annual=ann, engine="M22", cond="C",
                      path={"0": "STAGNATION_0", "M05": "NEGATIVE_M05"}[g], law=False))
for c in cases: c.setdefault("law", False)
eff = pd.read_csv(root / "Data/Education_UpperBound_Effect_M24c.csv")
base_year = [{k: (clean(v) if k not in ("case", "baseline") else v) for k, v in r.items()} for r in eff.to_dict("records")]
bt = pd.read_csv(root / "Basis/TaxBase_Ledger_Correspondence_M24c.csv")
short = {"identification": 170, "connection": 150, "missing": 120, "engine_line": 120}
basebox = []
for r in bt.to_dict("records"):
    basebox.append(dict(sector=r["sector"], engine_line=r["engine_line"], identification=r["identification"], connection=r["connection"], missing=r["missing"]))
data = dict(base)
data.update(schema=7, date="2026-12-25", model="M22累積統合 + 成長感度・LAW（M25）+ 政策整合（M24）+ F広基化・還元診断（M24b）+ 課税ベース識別・教育上限診断（M24c）",
            cases=cases, basebox=basebox, base_year=base_year, base_meta={"C24E0": lab["C24E0"], "C24EM": lab["C24EM"]})
ids = [c["id"] for c in cases]; assert len(ids) == len(set(ids))
for c in cases:
    ys = [r["year"] for r in c["annual"]]; assert ys == sorted(set(ys)) and ys[-1] == c["last"], c["id"]
out_json.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=0), encoding="utf-8")
enc = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
src = (root / "UI/Source_M24b/Comparison_M24b_Standalone.html").read_text(encoding="utf-8")
a, b = src.index('<section><details><summary>税率の区別'), src.index('<section><details id="rebatebox">')
static = src[a:b]
tpl = (root / "Code/Comparison_M24c.template.html").read_text(encoding="utf-8"); assert tpl.count("/*PAYLOAD*/") == 1
ta = tpl.index('<section><details><summary>税率の区別'); bb = tpl.index('<section><details id="basebox">')
tpl = tpl[:ta] + static + tpl[bb:]
out_html.write_text(tpl.replace("/*PAYLOAD*/", enc), encoding="utf-8"); print(len(cases), "cases", len(basebox), "sector rows", len(base_year), "education rows")
