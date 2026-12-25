"""Build the M24b viewer from the M24 final data.  Usage: Build_UI_M24b.py OUT_HTML OUT_JSON (paths relative to the delivery root).
Inputs: UI/Source_M24/UI_Data_M24_policy_consistency.json (94 cases), Data/Annual_Comparison_M24b.csv, Data/Allocation_Rebate_Ledger_M24b.csv, Config/Cases.csv.
Existing cases and default views are unchanged; the rebate runs are added as diagnostic cases and as a separate ledger table (no interpolation)."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
out_html, out_json = map(Path, sys.argv[1:3])
base = json.loads((root / "UI/Source_M24/UI_Data_M24_policy_consistency.json").read_text(encoding="utf-8"))
metric_keys = [k for k in base["metrics"] if not k.startswith("m20_")]
def clean(v):
    try: return None if (v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))) else float(v)
    except Exception: return None
cases = list(base["cases"]); lab = {r.case: r.label for r in pd.read_csv(root / "Config/Cases.csv").itertuples()}
m = pd.read_csv(root / "Data/Annual_Comparison_M24b.csv")
for cid, d in m.groupby("case"):
    if not cid.startswith("B24") or cid in ("B24RF1", "B24BR0G2"): continue
    d = d.sort_values("year"); g = d.profile.iloc[0].split("_")[0]; pol = d.policy.iloc[0]
    ann = [dict(year=int(r.year), **{k: clean(getattr(r, k, None)) for k in metric_keys}) for r in d.itertuples()]
    cases.append(dict(id="M24b_" + cid, label="診断：" + lab[cid], diagnostic=True, policy=pol, scenario="F還元診断（候補・未採用）", last=int(d.year.max()), stop=None,
                      status="M24b診断候補・独立検算未了", assumption="F還元候補（既定OFF）。基準・現金ゲート・分配基準は未裁定", model="M22累積統合 + M24b F還元候補（既定OFF）",
                      commit="c453beac71d10ced8b2d5ad9e8512fafcea579d1", date="2026-12-25", annual=ann, engine="M22", cond="C",
                      path={"0": "STAGNATION_0", "M05": "NEGATIVE_M05", "P50": "POSITIVE_P050"}[g], law=False))
for c in cases: c.setdefault("law", False)
led = pd.read_csv(root / "Data/Allocation_Rebate_Ledger_M24b.csv")
led = led[~led.case.isin(["B24BR0G2"])]
rebate = [{k: clean(v) if k not in ("case", "basis", "cash_gate", "growth") else v for k, v in r.items()} for r in led.to_dict("records")]
meta = {r["case"]: lab[r["case"]] for r in led.drop_duplicates("case").to_dict("records")}
data = dict(schema=6, date="2026-12-25", model="M22累積統合 + 成長感度・LAW（M25）+ 政策整合（M24）+ F広基化・還元診断（M24b）", commit=base["commit"], ui_commit=base["ui_commit"], cases=cases, metrics=base["metrics"], condition_map=base["condition_map"], rebate=rebate, rebate_meta=meta)
ids = [c["id"] for c in cases]; assert len(ids) == len(set(ids))
for c in cases:
    ys = [r["year"] for r in c["annual"]]; assert ys == sorted(set(ys)) and ys[-1] == c["last"], c["id"]
out_json.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=0), encoding="utf-8")
enc = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
# static tables of the M24 viewer are carried over from the M24 standalone by rebuilding them from the same sources
src = (root / "UI/Source_M24/Comparison_M24_Standalone.html").read_text(encoding="utf-8")
a, b = src.index('<section><details><summary>税率の区別'), src.index('<section><details><summary>計算条件と表示の定義')
static = src[a:b]
tpl = (root / "Code/Comparison_M24b.template.html").read_text(encoding="utf-8"); assert tpl.count("/*PAYLOAD*/") == 1
ta, tb_ = tpl.index('<section><details><summary>税率の区別'), tpl.index('<section><details><summary>計算条件と表示の定義')
reb_start = tpl.index('<section><details id="rebatebox">')
tpl = tpl[:ta] + static + tpl[reb_start:]
out_html.write_text(tpl.replace("/*PAYLOAD*/", enc), encoding="utf-8"); print(len(cases), "cases", len(rebate), "ledger rows")
