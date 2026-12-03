"""Aggregate the supplementary investigation (NON-CANONICAL). usage: python3 -I Audit_Analyze.py SENS_OUT DIAG_OUT HDIAG_OUT SLACK_OUT DEST"""
import csv, json, sys
from pathlib import Path
S, D, H, SL, DEST = (Path(a) for a in sys.argv[1:6]); DEST.mkdir(parents=True, exist_ok=True)
PATHS = ["BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M05"]
ver = []
def chk(name, ok, detail=""): ver.append(dict(check=name, ok=bool(ok), detail=detail))
def wr(name, rows):
    with open(DEST/name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# 1. N3 gap anatomy
an = []
for c in "AC":
    for p in PATHS:
        cm = json.load(open(S/f"{c}_{p}"/"common_n3.json")); sq, n = cm[0], cm[2]
        for i, yr in enumerate(range(2026, 2056)):
            r = n[i]; s = sq[i]; tax_real = r["policy_tax_delta_trn"]/s["coreD"]
            an.append(dict(condition=c, path=p, year=yr, gap_trn=r["GDP_minus_SQ_trn"], C_trn=r["GDP_C_difference_trn"], I_trn=r["GDP_I_difference_trn"],
                supply_absorbed_trn=r["GDP_supply_difference_trn"], core_trn=r["GDP_core_difference_trn"], other_trn=r["GDP_other_difference_trn"],
                unmet_trn=r["GDP_unmet_difference_trn"], policy_tax_nominal_trn=r["policy_tax_delta_trn"], policy_tax_real_trn=tax_real,
                SQ_real_GDP_trn=s["Y"], SQ_nominal_GDP_trn=s["N"], gap_pct_SQ=100*r["GDP_minus_SQ_trn"]/s["Y"],
                policy_tax_pct_SQ_nominal=100*r["policy_tax_delta_trn"]/s["N"], C_gap_per_real_tax=r["GDP_C_difference_trn"]/tax_real if tax_real > 1e-9 else None))
wr("N3_Gap_Anatomy.csv", an)
sumres = max(abs(a["gap_trn"]-(a["C_trn"]+a["I_trn"]+a["supply_absorbed_trn"]+a["core_trn"]+a["other_trn"]+a["unmet_trn"])) for a in an)
chk("N3 gap = core+C+I+supply+other+unmet (all 240 rows)", sumres < 1e-9, f"max residual {sumres:.2e}")
chk("N3 core difference is 0 in every row (no supply/labor connection in BASE_REPLAY)", max(abs(a["core_trn"]) for a in an) < 1e-12)
chk("N3 policy tax is ~0 before 2030", max(abs(a["policy_tax_nominal_trn"]) for a in an if a["year"] < 2030) < 1e-6)
# 2. income-index diagnostic
dr = []; sm = json.load(open(S/"Summary.json")) if (S/"Summary.json").exists() else None
for c in "AC":
    for p in PATHS:
        for t in ("AS_IS", "INCOME_INDEXED"):
            d = json.load(open(D/f"{c}_{p}_{t}.json"))
            for i, yr in enumerate(range(2026, 2056)):
                dr.append(dict(condition=c, path=p, variant=t, year=yr, gap_trn=d["gap"][i], C_trn=d["C"][i], policy_tax_nominal_trn=d["tax"][i],
                               N3_real_GDP_trn=d["real"][i], SQ_real_GDP_trn=d["sq"][i], gap_pct_SQ=100*d["gap"][i]/d["sq"][i], income_index=(d["idx"][i] if d["idx"] else 1.0)))
wr("N3_Income_Index_Diagnostic.csv", dr)
ix = {(r["condition"], r["path"], r["variant"], r["year"]): r for r in dr}
for c in "AC":
    for p in PATHS:
        a = [x for x in an if x["condition"] == c and x["path"] == p]
        chk(f"AS_IS reproduces sensitivity run {c}|{p} (gap, 30y)", max(abs(ix[(c, p, "AS_IS", x["year"])]["gap_trn"]-x["gap_trn"]) for x in a) < 1e-9)
    chk(f"INCOME_INDEXED equals AS_IS on BASE path {c} (index=1)", max(abs(ix[(c, "BASE_1PCT", "INCOME_INDEXED", y)]["gap_trn"]-ix[(c, "BASE_1PCT", "AS_IS", y)]["gap_trn"]) for y in range(2026, 2056)) < 1e-9)
# 3. H share diagnostic
hr = []
for c in "AC":
    for p in ("BASE_1PCT", "NEGATIVE_M05"):
        sqY = json.load(open(S/f"{c}_{p}"/"common_n3.json"))[0][-1]["Y"]; b = json.load(open(H/f"{c}_{p}_0.json"))
        for sh in ("0", "0.5", "1.0"):
            d = json.load(open(H/f"{c}_{p}_{sh}.json"))
            hr.append(dict(condition=c, path=p, H_share=float(sh), F_real_GDP_2055=d["real"][-1], delta_vs_share0_2055=d["real"][-1]-b["real"][-1], F_minus_SQ_2055=d["real"][-1]-sqY,
                           supply_term_2055=d["supply"][-1], unmet_total=sum(d["unmet"]), min_headroom_pct=100*min((k-e)/k for k, e in zip(d["capacity"], d["desired"]))))
wr("H_Share_Diagnostic.csv", hr)
for c in "AC":
    for p in ("BASE_1PCT", "NEGATIVE_M05"):
        f0 = json.load(open(S/f"{c}_{p}"/"f.json"))[0][-1]["real_gdp_trn"]
        chk(f"H share 0 reproduces F sensitivity run {c}|{p}", abs(json.load(open(H/f"{c}_{p}_0.json"))["real"][-1]-f0) < 1e-9)
# 4. supply/demand decomposition
dc = []
for c in "AC":
    for p in PATHS:
        d = S/f"{c}_{p}"; f = json.load(open(d/"f.json"))[0]; tr = json.load(open(d/"f"/"F_Runtime_Trace.json"))["years"]; cm = json.load(open(d/"common_n3.json")); sq, n = cm[0], cm[2]
        for i, yr in enumerate(range(2026, 2056)):
            s, t = sq[i], tr[i]; dY = f[i]["real_gdp_trn"]-s["Y"]; core = t["coreY"]-s["coreY"]; sup = 0.5*(t["supply"]-s["supply"]); C = t["C"]-s["C"]; I = t["I"]-s["I"]
            dc.append(dict(condition=c, path=p, year=yr, policy="F", total_vs_SQ=dY, supply_side_core_labor=core, supply_side_absorbed_capacity=sup, demand_C=C, demand_I=I, other=dY-core-sup-C-I))
            r = n[i]; dc.append(dict(condition=c, path=p, year=yr, policy="N3", total_vs_SQ=r["GDP_minus_SQ_trn"], supply_side_core_labor=r["GDP_core_difference_trn"],
                supply_side_absorbed_capacity=r["GDP_supply_difference_trn"], demand_C=r["GDP_C_difference_trn"], demand_I=r["GDP_I_difference_trn"], other=r["GDP_other_difference_trn"]+r["GDP_unmet_difference_trn"]))
wr("Supply_Demand_Decomposition.csv", dc)
chk("F decomposition: 'other' is small and path-stable (|other| < 0.7 for all rows)", max(abs(x["other"]) for x in dc if x["policy"] == "F") < 0.7)
# 5. slack sweep (cap binding threshold)
sr = []
for c in "AC":
    for pol in ("F", "N3"):
        b = json.load(open(SL/f"{c}_{pol}_0.02.json"))
        for sl in ("0.02", "0.01", "0.005", "0.0"):
            d = json.load(open(SL/f"{c}_{pol}_{sl}.json"))
            sr.append(dict(condition=c, policy=pol, slack=float(sl), binding_years=sum(1 for u in d["unmet"] if u > 1e-6), unmet_total_trn=sum(d["unmet"]), unmet_max_trn=max(d["unmet"]),
                           real_GDP_2055=d["real"][-1], delta_vs_slack0_02_2055=d["real"][-1]-b["real"][-1],
                           min_headroom_pct=100*min((k-e)/k for k, e in zip(d["capacity"], d["desired"]))))
wr("Slack_Diagnostic.csv", sr)
for c, pol, ref in (("A","F","f"),("A","N3","n3"),("C","F","f"),("C","N3","n3")):
    cm = json.load(open(S/f"{c}_BASE_1PCT"/"common_n3.json")); base = json.load(open(S/f"{c}_BASE_1PCT"/"f.json"))[0][-1]["real_gdp_trn"] if pol == "F" else cm[2][-1]["real_GDP_trn"]
    chk(f"slack 0.02 reproduces baseline {c}|{pol} 2055", abs(json.load(open(SL/f"{c}_{pol}_0.02.json"))["real"][-1]-base) < 1e-9)
json.dump(dict(overall="PASS" if all(v["ok"] for v in ver) else "FAIL", checks=ver), open(DEST/"Verification.json", "w"), indent=1, ensure_ascii=False)
print("overall", "PASS" if all(v["ok"] for v in ver) else "FAIL", len(ver), "checks")
for v in ver:
    if not v["ok"]: print("FAIL", v)
