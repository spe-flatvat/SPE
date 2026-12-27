"""Render UI/Comparison_M24at.html in headless Chromium, walk every growth x crisis x condition x metric selection and compare
what is shown with the aggregated CSVs and the case status.  usage (delivery directory): python -I -B Code/verify_ui.py"""
import json, pathlib
import pandas as pd
from playwright.sync_api import sync_playwright

A = pd.read_csv("Data/Public_Candidate_Annual.csv", low_memory=False).set_index(["run", "year"])
M = pd.read_csv("Data/RP024_Definitions.csv").set_index("metric")
S = json.load(open("Data/UI_Status.json"))["runs"]
WALK = """() => { const out=[]; const set=(id,v)=>{const e=document.getElementById(id); if(e.value!==v){e.value=v; e.onchange()} };
  const vals=id=>[...document.getElementById(id).options].map(o=>o.value);
  for(const g of vals('g')){set('g',g); for(const c of vals('c')){set('c',c); for(const d of vals('d')){set('d',d); for(const m of vals('m')){set('m',m); draw();
    out.push({g,c,d,m, rows:[...document.querySelectorAll('#t tr')].slice(1).map(r=>[r.dataset.run,...[...r.children].map(x=>x.textContent)]),
      paths:[...document.querySelectorAll('#s path')].map(p=>p.dataset.run), status:document.getElementById('status').textContent,
      def:document.getElementById('def').textContent, nan:document.getElementById('s').innerHTML.includes('NaN')})}}}} return out }"""
G = {"-0.005": "GM", "0.0": "G0"}
C = {"NONE": "PZ", "TAIWAN": "TW", "NANKAI": "NA", "COMPOUND": "CP"}
err, n = [], dict(selections=0, shown_values=0, missing_cells=0, not_applicable_rows=0)


def num(s):
    return float(s.replace(",", ""))


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport=dict(width=390, height=844))
    msgs = []
    pg.on("pageerror", lambda e: msgs.append(str(e)))
    pg.goto(pathlib.Path("UI/Comparison_M24at.html").resolve().as_uri())
    out = pg.evaluate(WALK)
    for o in out:
        n["selections"] += 1
        pre = f"{G[o['g']]}_{C[o['c']]}_{o['d']}_"
        m = o["m"]; info = M.loc[m]
        want = [pre + p_ for p_ in ("SQ", "F", "N3") if S.get(pre + p_, {}).get("state") == "OK"]
        if o["paths"] != want: err.append(("paths", pre, m, o["paths"], want))
        if o["nan"]: err.append(("nan", pre, m))
        if info.label not in o["def"] or str(info.unit) not in o["def"]: err.append(("unit", pre, m, o["def"][:60]))
        for row, pol in zip(o["rows"], ("SQ", "F", "N3")):
            run = pre + pol
            if S.get(run, {}).get("state") != "OK":
                n["not_applicable_rows"] += 1
                if row[0] != "" or row[2] != "対象外": err.append(("na", run, row))
                continue
            if row[0] != run or run not in o["status"]: err.append(("id", run, row[0]))
            x = A.loc[run][m]
            targets = [(row[2], x.loc[2027:2055].sum(min_count=29) if info.kind == "flow" else None), (row[3], x.loc[2055])]
            for i, (shown, t) in enumerate(targets):
                if i == 0 and info.kind != "flow":
                    if shown != "—": err.append(("kind", run, m, shown))
                    continue
                if pd.isna(t):
                    n["missing_cells"] += 1
                    if shown != "—": err.append(("missing", run, m, shown))
                    continue
                n["shown_values"] += 1
                tol = (0.5 if abs(t) >= 1000 else 0.05) + 29 * 5e-5
                if shown == "—" or abs(num(shown) - t) > tol: err.append(("value", run, m, shown, float(t)))
    # negative test: a stopped case must be reported as STOP and nothing may be drawn or tabulated in its place
    stop = pg.evaluate("""() => { S.runs['GM_PZ_PS4_N3']={state:'STOP',note:'試験用の停止表示'};
      const set=(id,v)=>{const e=document.getElementById(id); e.value=v; e.onchange()}; set('g','-0.005'); set('c','NONE'); set('d','PS4'); draw();
      return {paths:[...document.querySelectorAll('#s path')].map(p=>p.dataset.run), table:document.getElementById('t').textContent,
              status:document.getElementById('status').textContent, legend:document.getElementById('legend').textContent}}""")
    pg.reload()
    pg.select_option("#c", "NONE"); pg.select_option("#d", "PS4")
    pg.screenshot(path="Results/UI_Screenshot_390px.png", full_page=True)
    b.close()
ok = "GM_PZ_PS4_N3" not in stop["paths"] and "GM_PZ_P_N3" not in stop["paths"] and "N3STOP" in stop["table"] and "STOP" in stop["status"] and "N3" not in stop["legend"]
res = dict(browser="headless Chromium (not a physical device)", **n, errors=len(err), first_errors=[str(e) for e in err[:10]],
           page_errors=msgs, stop_negative_test=("PASS" if ok else "FAIL"), stop_negative_test_observed=stop)
json.dump(res, open("Results/UI_Verification.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
