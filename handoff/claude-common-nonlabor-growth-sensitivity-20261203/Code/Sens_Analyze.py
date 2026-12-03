"""Aggregate sensitivity outputs into annual CSV + summary JSON (NON-CANONICAL)."""
import csv, json, sys
from pathlib import Path
OUT = Path(sys.argv[1]); DEST = Path(sys.argv[2]); DEST.mkdir(parents=True, exist_ok=True)
PATHS = ["BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M05"]
EPS = 1e-9
ann = []
for cond in ("A", "C"):
    for p in PATHS:
        d = OUT / f"{cond}_{p}"
        f = json.load(open(d/"f.json")); tr = json.load(open(d/"f"/"F_Runtime_Trace.json"))["years"]
        c = json.load(open(d/"common_n3.json"))
        sq, n3 = c[0], c[2]
        for i, yr in enumerate(range(2026, 2056)):
            fr, ft, s, n = f[0][i], tr[i], sq[i], n3[i]
            assert fr["year"] == ft["year"] == s["year"] == n["year"] == yr
            for pol, real, des, cap, unm, sup, ck, nlf in (
                ("SQ", s["Y"], s["desired"], s["capacity"], s["unmet"], s["supply"], s["K"], s["nonlabor_factor"]),
                ("F", fr["real_gdp_trn"], ft["desired"], ft["capacity"], ft["unmet"], ft["supply"], ft["K"], ft["nonlabor_factor"]),
                ("N3", n["real_GDP_trn"], n["desired_real_GDP_trn"], n["supply_ceiling_real_trn"], n["unmet_demand_real_trn"], n["supply_real_trn"], n["capital_total_real_proxy_trn"], s["nonlabor_factor"])):
                ann.append(dict(condition=cond, path=p, policy=pol, year=yr, real_gdp_trn=real, desired_trn=des,
                                capacity_trn=cap, unmet_trn=unm, supply_term_trn=sup, policy_capital_trn=ck, nonlabor_factor=nlf,
                                binding=int(unm > EPS)))
with open(DEST/"Annual_Results.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(ann[0])); w.writeheader(); w.writerows(ann)
idx = {(r["condition"], r["path"], r["policy"], r["year"]): r for r in ann}
def y(c, p, pol, yr): return idx[(c, p, pol, yr)]["real_gdp_trn"]
cmp_rows, summ = [], {}
for c in ("A", "C"):
    for p in PATHS:
        for pol in ("SQ", "F", "N3"):
            rows = [idx[(c, p, pol, yr)] for yr in range(2026, 2056)]
            b = [y(c, "BASE_1PCT", pol, yr) for yr in range(2026, 2056)]
            for yr in range(2026, 2056):
                r = idx[(c, p, pol, yr)]
                sqv = y(c, p, "SQ", yr); base = y(c, "BASE_1PCT", pol, yr); sqb = y(c, "BASE_1PCT", "SQ", yr)
                cmp_rows.append(dict(condition=c, path=p, policy=pol, year=yr, real_gdp_trn=r["real_gdp_trn"],
                    diff_vs_SQ_trn=r["real_gdp_trn"]-sqv, ratio_vs_SQ=r["real_gdp_trn"]/sqv,
                    own_loss_vs_M20_baseline_trn=r["real_gdp_trn"]-base, own_loss_vs_M20_baseline_pct=100*(r["real_gdp_trn"]/base-1),
                    normal_effect_vs_SQ_at_baseline_trn=base-sqb,
                    counteraction_trn=(r["real_gdp_trn"]-sqv)-(base-sqb),
                    desired_trn=r["desired_trn"], capacity_trn=r["capacity_trn"], unmet_trn=r["unmet_trn"], binding=r["binding"]))
            unm = [r["unmet_trn"] for r in rows]
            summ[f"{c}|{p}|{pol}"] = dict(real2055=rows[-1]["real_gdp_trn"], cum_real_2026_2055=sum(r["real_gdp_trn"] for r in rows),
                diff_vs_SQ_2055=rows[-1]["real_gdp_trn"]-y(c, p, "SQ", 2055), ratio_vs_SQ_2055=rows[-1]["real_gdp_trn"]/y(c, p, "SQ", 2055),
                own_loss_2055_pct=100*(rows[-1]["real_gdp_trn"]/b[-1]-1), own_loss_2055_trn=rows[-1]["real_gdp_trn"]-b[-1],
                own_loss_cum_trn=sum(r["real_gdp_trn"] for r in rows)-sum(b),
                binding_years=sum(r["binding"] for r in rows), unmet_total_trn=sum(unm), unmet_max_trn=max(unm),
                first_binding_year=next((r["year"] for r in [idx[(c, p, pol, yy)] for yy in range(2026, 2056)] if r["binding"]), None))
with open(DEST/"Comparison_Annual.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(cmp_rows[0])); w.writeheader(); w.writerows(cmp_rows)
json.dump(summ, open(DEST/"Summary.json", "w"), indent=1)
# decomposition 2055: normal (base F-SQ) vs counteraction
dec = {}
for c in ("A", "C"):
    for p in PATHS:
        for pol in ("F", "N3"):
            tot = y(c, p, pol, 2055)-y(c, p, "SQ", 2055); nrm = y(c, "BASE_1PCT", pol, 2055)-y(c, "BASE_1PCT", "SQ", 2055)
            dec[f"{c}|{p}|{pol}"] = dict(total_vs_SQ_2055=tot, normal_time_effect=nrm, counteraction=tot-nrm,
                                         log_diff_vs_SQ=__import__("math").log(y(c, p, pol, 2055)/y(c, p, "SQ", 2055)))
json.dump(dec, open(DEST/"Decomposition_2055.json", "w"), indent=1)
print("rows", len(ann), len(cmp_rows))
print(f"{'cond':4}{'path':17}{'pol':4}{'Y2055':>9}{'vsSQ':>8}{'ratio':>8}{'loss%':>8}{'bindY':>6}{'unmetTot':>10}{'unmetMax':>9}{'firstB':>7}")
for k, v in summ.items():
    c, p, pol = k.split("|")
    print(f"{c:4}{p:17}{pol:4}{v['real2055']:9.2f}{v['diff_vs_SQ_2055']:8.2f}{v['ratio_vs_SQ_2055']:8.4f}{v['own_loss_2055_pct']:8.2f}{v['binding_years']:6d}{v['unmet_total_trn']:10.2f}{v['unmet_max_trn']:9.2f}{str(v['first_binding_year']):>7}")
print(); [print(k, {a: round(b, 4) for a, b in v.items()}) for k, v in dec.items()]
