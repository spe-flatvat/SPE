"""Build the M24 viewer from the M25 final data.  Usage: Build_UI_M24.py OUT_HTML OUT_JSON (paths relative to the delivery root).
Inputs: UI/Source_M25/UI_Data_M25.json (80 cases), Data/Annual_Comparison_M24.csv, Config/Cases.csv, Data/Rate_Audit_M24.csv, Data/F_Decomposition_M24.csv.
Only the diagnostic control cases are added (default views are unchanged: the M25 data stay as delivered; no existing calculation was changed)."""
import json, math, sys
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent.parent
out_html, out_json = map(Path, sys.argv[1:3])
base = json.loads((root / "UI/Source_M25/UI_Data_M25.json").read_text(encoding="utf-8"))
metric_keys = [k for k in base["metrics"] if not k.startswith("m20_")]
def clean(v):
    try: return None if (v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))) else float(v)
    except Exception: return None
cases = list(base["cases"]); lab = {r.case: r.label for r in pd.read_csv(root / "Config/Cases.csv").itertuples()}
m = pd.read_csv(root / "Data/Annual_Comparison_M24.csv")
for cid, d in m.groupby("case"):
    if not cid.startswith("M24") or cid == "M24RF0": continue
    d = d.sort_values("year"); g, var = d.profile.iloc[0].split("_", 1); pol = d.policy.iloc[0]
    ann = [dict(year=int(r.year), **{k: clean(getattr(r, k, None)) for k in metric_keys}) for r in d.itertuples()]
    cases.append(dict(id="M24_" + cid, label="診断対照：" + lab[cid], diagnostic=True, policy=pol, scenario="診断対照（政策案ではない・非採用）", last=int(d.year.max()), stop=None,
                      status="M24診断対照・独立検算未了", assumption="F税率経路の1要素を外す／起算月・年度近似の感度" , model="M22累積統合 + M24診断ゲート（既定OFF）",
                      commit="33f5e02a1cc891dc8d38aeabe6a47f56c07cfe0a", date="2026-12-25", annual=ann, engine="M22", cond="C", path="STAGNATION_0" if g == "0" else "NEGATIVE_M05", law=False))
for c in cases: c.setdefault("law", False)
data = dict(schema=5, date="2026-12-25", model="M22累積統合 + 成長感度・成立法LAW（M25）+ 政策整合・F要因分解（M24）", commit=base["commit"], ui_commit=base["ui_commit"], cases=cases, metrics=base["metrics"], condition_map=base["condition_map"])
ids = [c["id"] for c in cases]; assert len(ids) == len(set(ids))
for c in cases:
    ys = [r["year"] for r in c["annual"]]; assert ys == sorted(set(ys)) and ys[-1] == c["last"], c["id"]
# static tables (generated from the data files)
ra = pd.read_csv(root / "Data/Rate_Audit_M24.csv"); P = lambda x: f"{100 * x:.4g}%"
def rrow(case, name):
    x = ra[ra.case == case].set_index("year"); return f"<tr><td>{name}</td>" + "".join(f"<td>{P(x.loc[y,'effective_standard'])} / {P(x.loc[y,'effective_food'])}</td>" for y in (2027, 2028, 2029, 2030, 2033)) + "</tr>"
rate = ('<table class="rates"><caption>年次換算の標準税率／食料品税率（実効値。モデルが実際に使った値）</caption><tr><th>設定</th><th>2027</th><th>2028</th><th>2029</th><th>2030</th><th>2033</th></tr>'
        + rrow("G0Q", "SQ（時限措置なし）") + rrow("W0Q", "SQ＋成立法（暦年・月数加重）") + rrow("M24YQ0", "SQ＋成立法（年度近似 1/1/8%）") + rrow("G0F", "F（政策原本・1月起算）") + rrow("M24FA0", "F（2027年は4月起算の感度）")
        + rrow("W0F", "F＋成立法（Fは低い方＝Fと同一）") + rrow("G0N", "N3（時限措置なし）") + rrow("W0N", "N3＋成立法")
        + '<tr><td>法定（月次）</td><td colspan="2">2027-04〜2029-03：飲食料品1%（前後は8%）</td><td colspan="3">標準10%・外食酒類は不変</td></tr></table>')
fd = pd.read_csv(root / "Data/F_Decomposition_M24.csv")
def frow(g, y, v, name):
    r = fd[(fd.growth == g) & (fd.year == y) & (fd.variable == v)].iloc[0]; f = lambda x: f"{x:+.1f}"
    return (f"<tr><td>{'0%' if g=='0' else '−0.5%'}・{y}・{name}</td><td>{f(r.gap_F_minus_SQ)}</td><td>{f(r.effect_remove_food1)}</td><td>{f(r.effect_remove_cut33)}</td><td>{f(r.effect_remove_broaden)}</td><td>{f(r.interaction_nonadditive)}</td><td>{f(r.other_F_mechanisms_FsqRates_minus_SQ)}</td></tr>")
ft = ('<table class="fdec"><caption>F−SQの差（兆円）と、Fの税率要素を1つ外した差分</caption><tr><th>条件</th><th>F−SQ</th><th>食料品1%を外す</th><th>2033年5%化を外す</th><th>医療広基化を外す</th><th>非加法の残り</th><th>他のF機構</th></tr>'
      + "".join(frow(g, y, v, n) for g in ("0", "M05") for y in (2042, 2055) for v, n in (("gdp_real", "実質GDP"), ("nominal_tax", "名目税収"), ("gov_debt_gg", "政府債務")))
      + '</table><p>各列は「F全体 − その要素を外したF」。F−SQ ≈（3要素の合計）＋非加法＋他のF機構。</p>')
data_json = json.dumps(data, ensure_ascii=False, allow_nan=False)
out_json.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=0), encoding="utf-8")
enc = data_json.replace("<", "\\u003c")
tpl = (root / "Code/Comparison_M24.template.html").read_text(encoding="utf-8"); assert tpl.count("/*PAYLOAD*/") == 1
html = tpl.replace("/*RATE_TABLE*/", rate).replace("/*F_TABLE*/", ft).replace("/*PAYLOAD*/", enc)
out_html.write_text(html, encoding="utf-8"); print(len(cases), "cases", len(html), "bytes")
