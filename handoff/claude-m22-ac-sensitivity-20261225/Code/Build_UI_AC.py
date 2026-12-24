"""Build the A/C + growth-path viewer.  Usage: Build_UI_AC.py OUT_HTML OUT_JSON
Inputs (relative to the delivery root): UI/Source_Business/UI_Data.json (Business Work, fixed 6948ae06),
Data/Annual_Comparison_M22_AC.csv, Data/Old_M20_Annual_Results.csv, Config/Condition_Map.csv.
Missing values stay null (never imputed).  Business cases are kept as they are; only cond/path/engine/label fields are added."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
out_html, out_json = map(Path, sys.argv[1:3])
base = json.loads((root / "UI/Source_Business/UI_Data.json").read_text(encoding="utf-8"))
PATH_LABEL = {"BASE_1PCT": "+1.0%", "DECLINE_1_06_03": "逓減", "STAGNATION_0": "0%", "NEGATIVE_M05": "−0.5%"}
def clean(v):
    if v is None: return None
    try:
        return None if (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else (float(v) if not isinstance(v, (int, float)) else v)
    except Exception: return None
cases = []
BASE_MAP = {"IQ0": "SQ", "IF0": "F", "IN0": "N3"}
for c in base["cases"]:
    c = dict(c); c["engine"] = "M22"; c["cond"] = "C"; c["path"] = "NEGATIVE_M05"
    if c["id"] in BASE_MAP: c["label"] = f"{c['policy']}・C条件・{PATH_LABEL['NEGATIVE_M05']}（M22基準）"
    else: c["label"] = c["label"] + "（C・−0.5%）"
    cases.append(c)
metric_keys = list(base["metrics"].keys())
m22 = pd.read_csv(root / "Data/Annual_Comparison_M22_AC.csv")
NEW = {"AQ0": ("A", "NEGATIVE_M05"), "AF0": ("A", "NEGATIVE_M05"), "AN0": ("A", "NEGATIVE_M05"), "BQ0": ("C", "BASE_1PCT"), "BF0": ("C", "BASE_1PCT"), "BN0": ("C", "BASE_1PCT")}
for cid, (cond, path) in NEW.items():
    d = m22[m22.case == cid].sort_values("year")
    ann = [dict(year=int(r.year), **{k: clean(getattr(r, k)) for k in metric_keys}) for r in d.itertuples()]
    pol = d.policy.iloc[0]
    cases.append(dict(id=cid, label=f"{pol}・{cond}条件・{PATH_LABEL[path]}（M22）", diagnostic=False, policy=pol, scenario="ROW債なし", last=int(d.year.max()), stop=None,
                      status="新規実計算・Claude補完環境・独立検算未了" + ("・出力はC・−0.5%と同一" if cond == "A" else ""), assumption="追加候補OFF", model="Claude補完環境の新規実計算",
                      commit=base["commit"], date="2026-12-25", annual=ann, engine="M22", cond=cond, path=path))
old = pd.read_csv(root / "Data/Old_M20_Annual_Results.csv")
OLDM = {"real_gdp_trn": "gdp_real", "desired_trn": "m20_desired", "capacity_trn": "m20_capacity", "unmet_trn": "m20_unmet", "supply_term_trn": "m20_supply_term", "policy_capital_trn": "m20_policy_capital", "nonlabor_factor": "m20_nonlabor_factor"}
for (cond, path, pol), d in old.groupby(["condition", "path", "policy"]):
    d = d.sort_values("year")
    ann = [dict(year=int(r["year"]), **{v: clean(float(r[k])) for k, v in OLDM.items()}) for _, r in d.iterrows()]
    cases.append(dict(id=f"M20_{cond}_{path}_{pol}", label=f"{pol}・{cond}条件・{PATH_LABEL[path]}（旧M20）", diagnostic=False, policy=pol, scenario="旧M20動学段", last=int(d.year.max()), stop=None,
                      status="旧固定24ケース再利用・別モデル", assumption="M20動学段・共通非労働成長経路", model="旧M20動学段（固定 6ffd83bb／5092714f）", commit="5092714fa0fea288e346934c0231e78f3304156a", date="2026-12-03",
                      annual=ann, engine="M20", cond=cond, path=path))
metrics = dict(base["metrics"])
metrics.update({"m20_desired": {"label": "需要（旧M20のみ）", "unit": "兆円・実質・旧M20動学段"}, "m20_capacity": {"label": "供給上限（旧M20のみ）", "unit": "兆円・実質・旧M20動学段"},
                "m20_unmet": {"label": "未充足需要（旧M20のみ）", "unit": "兆円・実質・旧M20動学段"}, "m20_supply_term": {"label": "供給項（旧M20のみ）", "unit": "兆円・実質・旧M20動学段"},
                "m20_policy_capital": {"label": "政策資本（旧M20のみ）", "unit": "兆円・実質・旧M20動学段"}, "m20_nonlabor_factor": {"label": "非労働係数（旧M20のみ）", "unit": "指数・2026=1"}})
metrics["gdp_real"] = dict(metrics["gdp_real"]); metrics["gdp_real"]["unit"] = "兆円・モデル2026年価格（旧M20系列も同欄）"
cmap = pd.read_csv(root / "Config/Condition_Map.csv").fillna("").to_dict("records")
data = dict(schema=2, date="2026-12-25", model="M22累積統合 + A/C・非労働成長経路", commit=base["commit"], ui_commit="6948ae06c75a513c28824f52d2bb263438005a65", cases=cases, metrics=metrics, condition_map=cmap)
ids = [c["id"] for c in cases]
assert len(ids) == len(set(ids))
for c in cases:
    ys = [r["year"] for r in c["annual"]]
    assert ys == sorted(set(ys)) and ys[-1] == c["last"], c["id"]
out_json.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=0), encoding="utf-8")
encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
tpl = (root / "Code/Comparison_AC.template.html").read_text(encoding="utf-8")
assert tpl.count("/*PAYLOAD*/") == 1
out_html.write_text(tpl.replace("/*PAYLOAD*/", encoded), encoding="utf-8")
print(len(cases), "cases", len(encoded), "bytes data")
