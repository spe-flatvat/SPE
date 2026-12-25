"""Build the M25 viewer from the M24 final data.  Usage: Build_UI_M25.py OUT_HTML OUT_JSON  (paths relative to the delivery root)
Inputs: UI/Source_M24/UI_Data_M24.json (M24 final data, 55 cases), Data/Annual_Comparison_M25.csv, Config/Cases.csv.  Missing stays null."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
out_html, out_json = map(Path, sys.argv[1:3])
base = json.loads((root / "UI/Source_M24/UI_Data_M24.json").read_text(encoding="utf-8"))
metric_keys = [k for k in base["metrics"] if not k.startswith("m20_")]
def clean(v):
    if v is None: return None
    try: return None if (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else float(v)
    except Exception: return None
PATH = {"M05": "NEGATIVE_M05", "M025": "NEGATIVE_M025", "0": "STAGNATION_0", "P025": "POSITIVE_P025", "P050": "POSITIVE_P050", "P100": "BASE_1PCT", "P075": "POSITIVE_P075"}
LAB = {"NEGATIVE_M05": "−0.5%", "NEGATIVE_M025": "−0.25%", "STAGNATION_0": "0%", "POSITIVE_P025": "+0.25%", "POSITIVE_P050": "+0.5%", "BASE_1PCT": "+1.0%", "POSITIVE_P075": "+0.75%"}
cases = list(base["cases"]); have = {c["id"] for c in cases}
m = pd.read_csv(root / "Data/Annual_Comparison_M25.csv")
for cid, d in m.groupby("case"):
    uid = "M25_" + cid
    if cid in {"IQ0","IF0","IN0","GMQ","GMF","GMN","G0Q","G0F","G0N","BQ0","BF0","BN0"}: continue   # already in the M24 data under the same id
    _, g, law = d.profile.iloc[0].split("_"); path = PATH[g]; on = law == "LAW"; pol = d.policy.iloc[0]; d = d.sort_values("year")
    ann = [dict(year=int(r.year), **{k: clean(getattr(r, k, None)) for k in metric_keys}) for r in d.itertuples()]
    diag = path == "POSITIVE_P075"
    lab = f"{pol}・C条件・{LAB[path]}・{'LAWあり' if on else 'LAWなし'}（M22" + ("・閾値探索診断）" if diag else "・M25候補）")
    cases.append(dict(id=uid, label=lab, diagnostic=diag, policy=pol, scenario="ROW債なし" if not diag else "診断候補（非採用）", last=int(d.year.max()), stop=None,
                      status="M25限定候補・独立検算未了" + ("・LAWはSQ/N3の食料品税率のみ変更（Fは同一）" if on else ""), assumption="追加候補OFF" + ("・成立法LAW" if on else ""), model="Claude補完環境の新規実計算",
                      commit="8699adde66931a9bb56b4fc7c184d2ccc13b2839", date="2026-12-25", annual=ann, engine="M22", cond="C", path=path, law=on))
for c in cases:
    c.setdefault("law", False)
# condition map (C rows only for new paths; A not run)
cm = [r for r in base["condition_map"] if r["path"] not in ("POSITIVE_P025", "POSITIVE_P050")]
m22 = {(c["cond"], c["path"], c["policy"]) for c in cases if c["engine"] == "M22" and not c.get("diagnostic") and not c["law"]}
for cond in "AC":
    for path in ("POSITIVE_P050", "POSITIVE_P025"):
        for pol in ("SQ", "F", "N3"):
            ok = (cond, path, pol) in m22
            cm.append(dict(condition=cond, path=path, policy=pol, old_M20_rows="", old_M20_status="旧原本なし（M25追加経路）", m22_case="", m22_status="実計算済み" if ok else "未実行",
                           reason="技術成長率の置換のみ（M25限定候補）" if ok else "A条件はM22に消費箇所がなくC条件と同一出力のため実行していない"))
for r in cm:
    if r["path"] == "STAGNATION_0" and r["condition"] == "C": r["reason"] = "技術成長率の置換のみ（M24限定候補）。0%は中立参照候補（正式基準は未裁定）"
data = dict(schema=4, date="2026-12-25", model="M22累積統合 + 成長感度・成立法LAW（M25）", commit=base["commit"], ui_commit=base["ui_commit"], cases=cases, metrics=base["metrics"], condition_map=cm)
ids = [c["id"] for c in cases]; assert len(ids) == len(set(ids))
for c in cases:
    ys = [r["year"] for r in c["annual"]]; assert ys == sorted(set(ys)) and ys[-1] == c["last"], c["id"]
out_json.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=0), encoding="utf-8")
enc = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
tpl = (root / "Code/Comparison_M25.template.html").read_text(encoding="utf-8"); assert tpl.count("/*PAYLOAD*/") == 1
out_html.write_text(tpl.replace("/*PAYLOAD*/", enc), encoding="utf-8"); print(len(cases), "cases", len(enc), "bytes")
