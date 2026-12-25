"""Build the M24 viewer from the M23 final data.  Usage: Build_UI_M24.py OUT_HTML OUT_JSON   (run from anywhere; paths relative to the delivery root)
Inputs: UI/Source_M23/UI_Data_AC.json (M23 final data, 43 cases), Data/Annual_Comparison_M24.csv (new runs), Data/Old_M20_Annual_Results.csv.
Missing values stay null (never imputed).  M23 cases are kept unchanged."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
out_html, out_json = map(Path, sys.argv[1:3])
base = json.loads((root / "UI/Source_M23/UI_Data_AC.json").read_text(encoding="utf-8"))
metric_keys = [k for k in base["metrics"] if not k.startswith("m20_")]
def clean(v):
    if v is None: return None
    try: return None if (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else float(v)
    except Exception: return None
cases = list(base["cases"]); have = {c["id"] for c in cases}
m24 = pd.read_csv(root / "Data/Annual_Comparison_M24.csv")
PL = {"C_G_M025": ("C", "NEGATIVE_M025", "−0.25%", False), "C_G_000": ("C", "STAGNATION_0", "0%", False),
      "EVT_A_OLD_M05": ("C", "NEGATIVE_M05", "旧イベント系列A写像・−0.5%", True), "EVT_C_OLD_M05": ("C", "NEGATIVE_M05", "旧イベント系列C写像・−0.5%", True)}
for cid, d in m24.groupby("case"):
    prof = d.profile.iloc[0]
    if prof not in PL or cid in have: continue
    cond, path, lab, diag = PL[prof]; d = d.sort_values("year"); pol = d.policy.iloc[0]
    ann = [dict(year=int(r.year), **{k: clean(getattr(r, k, None)) for k in metric_keys}) for r in d.itertuples()]
    if diag:
        cases.append(dict(id=cid, label=f"{pol}・{lab}（診断・非採用）", diagnostic=True, policy=pol, scenario="診断候補（非採用）", last=int(d.year.max()), stop=None,
                          status="M24診断・旧原本の数値を技術水準へ写像・独立検算未了・A/Cの復元ではない", assumption="追加候補OFF・C・−0.5%基準経路の技術成長のみ置換", model="Claude補完環境の新規実計算", commit="46b9ee791376f91617eb8b560763dbc4eb730695",
                          date="2026-12-25", annual=ann, engine="M22", cond=cond, path=path))
    else:
        cases.append(dict(id=cid, label=f"{pol}・{cond}条件・{lab}（M22・M24候補）", diagnostic=False, policy=pol, scenario="ROW債なし", last=int(d.year.max()), stop=None,
                          status="M24限定候補・技術成長率のみ置換・独立検算未了", assumption="追加候補OFF", model="Claude補完環境の新規実計算", commit="46b9ee791376f91617eb8b560763dbc4eb730695",
                          date="2026-12-25", annual=ann, engine="M22", cond=cond, path=path))
# condition map: 2 conditions x 5 paths x 3 policies
OLD = {(r["condition"], r["path"], r["policy"]): r for r in base["condition_map"]}
m22 = {(c["cond"], c["path"], c["policy"]): c["id"] for c in cases if c["engine"] == "M22" and not c.get("diagnostic")}
cmap = []
for cond in "AC":
    for path in ("BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M025", "NEGATIVE_M05"):
        for pol in ("SQ", "F", "N3"):
            o = OLD.get((cond, path, pol)); cid = m22.get((cond, path, pol), "")
            if cid: st, why = "実計算済み", ("技術成長率の置換のみ（M24限定候補）" if path in ("STAGNATION_0", "NEGATIVE_M025") else ("M23の経路起動" if path != "NEGATIVE_M05" or cond == "A" else "Work固定環境の独立検算済み")) + ("。A条件はC条件と出力同一" if cond == "A" else "")
            elif path == "DECLINE_1_06_03": st, why = "限定STOP", "年次の技術成長入力が固定原本に存在しない。補間・創作はしない（Owner判断）"
            elif cond == "A": st, why = "未実行", "A条件のM22消費箇所が無くC条件と同一出力のため実行していない"
            else: st, why = "限定STOP", "Owner判断"
            cmap.append(dict(condition=cond, path=path, policy=pol, old_M20_rows=(o or {}).get("old_M20_rows", ""), old_M20_status=(o or {}).get("old_M20_status", "旧原本なし（M24追加経路）"), m22_case=cid, m22_status=st, reason=why))
data = dict(schema=3, date="2026-12-25", model="M22累積統合 + A/C・非労働成長経路（M24）", commit=base["commit"], ui_commit=base["ui_commit"], cases=cases, metrics=base["metrics"], condition_map=cmap)
ids = [c["id"] for c in cases]; assert len(ids) == len(set(ids))
for c in cases:
    ys = [r["year"] for r in c["annual"]]; assert ys == sorted(set(ys)) and ys[-1] == c["last"], c["id"]
out_json.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=0), encoding="utf-8")
encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
tpl = (root / "Code/Comparison_M24.template.html").read_text(encoding="utf-8")
assert tpl.count("/*PAYLOAD*/") == 1
out_html.write_text(tpl.replace("/*PAYLOAD*/", encoded), encoding="utf-8")
print(len(cases), "cases", len(encoded), "bytes data")
