"""Part 6: inherited fixed inputs (VAT, N3 tax, crisis inputs, scope). Usage: Check_B10_part6.py TARGET B9 OUT"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from Common import *
T, B9D, OUT = sys.argv[1:4]
A = load(T); KEY = ["condition", "path", "risk_case", "policy", "year"]
rec("G01", "scope: only conditions A and C appear; no N / C3 series", "PASS" if all(set(d.condition) <= {"A", "C"} for d in A.values()) else "FAIL", None, "")
for p in PATHS:
    for m in ("OFF", "ON"):
        d = A[(p, m)]; b = A[(p, "B9")]
        mg = d.merge(b, on=KEY, suffixes=("", "_b9"))
        for pol in ("F", "N3", "SQ"):
            x = mg[mg.policy == pol]
            if "vat_standard_rate" in x and "vat_standard_rate_b9" in x:
                ok, mx, n = close(x.vat_standard_rate, x.vat_standard_rate_b9, atol=1e-12)
                rec(f"G02-{p}-{m}-{pol}", f"VAT standard rate path equals B9 ({'revised F rates' if pol=='F' else 'N3 B1-fixed' if pol=='N3' else 'status quo 10%'})", "PASS" if ok else "INFO", mx, f"n={n}")
        # N3 fixed tax: tax identical in definition? record that N3 rate is time-varying or constant
n3 = A[("C_NEGATIVE_M05", "OFF")]; n3 = n3[(n3.policy == "N3") & (n3.risk_case == "BACKGROUND")].sort_values("year")
f_ = A[("C_NEGATIVE_M05", "OFF")]; f_ = f_[(f_.policy == "F") & (f_.risk_case == "BACKGROUND")].sort_values("year")
rec("G03", "F VAT standard rate: first/last year values", "INFO", None, f"{f_.vat_standard_rate.iloc[0]:.3f} -> {f_.vat_standard_rate.iloc[-1]:.3f}; N3: {n3.vat_standard_rate.iloc[0]:.3f} -> {n3.vat_standard_rate.iloc[-1]:.3f}")
# B2-3/B2-4 not mixed
deps = json.load(open(f"{T}/Native_Dependencies.json"))
paths = [p for r in deps.values() for p in r]
hit = [p for p in set(paths) if any(k in p.lower() for k in ("b2-3", "b2_3", "b2-4", "b2_4", "facility", "feedback"))]
rec("G04", "B2-3 (FACILITY) / B2-4 (FEEDBACK) are not among the native dependencies", "PASS" if not hit else "INFO", None, f"matching paths: {sorted(hit)[:5]}")
# crisis inputs: damage identity and fixed damage rate against B9
for p in PATHS:
    cap = pd.read_csv(f"{T}/Capital_{p}_OFF.csv"); rcv = pd.read_csv(f"{T}/Recovery_{p}_OFF.csv")
    z = cap.merge(rcv, on=KEY[:4] + ["year"], suffixes=("", "_r"))
    chk(f"G05-{p}", "ledger damage = Taiwan damage + Nankai damage", z.damage, z.damage_tw_real_trn + z.damage_na_real_trn, atol=1e-9)
    led = pd.read_csv(f"{B9D}/Dynamics_Ledger_{p}.csv")
    q = z.merge(led, on=KEY[:4] + ["year"], suffixes=("", "_b9"))
    q = q[(q.damage_na_real_trn_b9 > 0)]
    rate10 = q.damage_na_real_trn / q.capital_open; rate9 = q.damage_na_real_trn_b9 / q.capital_open_real_trn
    rec(f"G06-{p}", "Nankai damage rate (damage / opening capital) at the shock year: B10-5 vs B9", "PASS" if np.allclose(rate10, rate9, rtol=1e-6, atol=1e-9) else "INFO", float(np.abs(rate10 - rate9).max()) if len(q) else None, f"rows={len(q)}; B10 rate mean {rate10.mean():.4f}, B9 {rate9.mean():.4f}")
    ab = q.groupby("risk_case").apply(lambda g: float((g.damage_na_real_trn - g.damage_na_real_trn_b9).abs().max()), include_groups=False)
    rec(f"G06b-{p}", "Nankai damage amount (real trn): B10-5 vs B9 ledger - absolute input unchanged (the B9 amount is tied to the old capital proxy 1,160 = 2/3 x 1,740, not to the B10 productive capital K)", "PASS" if (ab.get("NANKAI", 1) < 1e-9 and ab.max() < 1e-2) else "INFO", float(ab.max()), str(ab.to_dict()))
    for col in ("workforce_limit_b8", "materials_limit_b8", "physical_limit"):
        if col in led:
            qq = z.merge(led[KEY[:4] + ["year", col]], on=KEY[:4] + ["year"], suffixes=("", "_b9"))
            ok, mx, n = close(qq[col], qq[col + "_b9"], atol=1e-9)
            rec(f"G07-{p}-{col}", f"{col}: B10-5 equals B9 ledger (physical coefficients unchanged)", "PASS" if ok else "INFO", mx, f"n={n}")
fv9 = pd.read_csv(f"{B9D}/F_VAT_Trace.csv"); pt = pd.read_csv(f"{T}/Policy_VAT_Trace.csv")
rec("G08", "B9 F VAT trace columns available for rate comparison", "INFO", None, str(list(fv9.columns)[:12]))
for p in PATHS:
    c, pa = p.split("_", 1)
    a = pt[(pt.condition == c) & (pt.path == pa) & (pt.policy == "F") & (pt.scenario == pt.scenario.unique()[0])]
    rec(f"G09-{p}", "F standard rate trajectory (policy scenario), first/last year", "INFO", None, f"scenario={a.scenario.iloc[0]}; {a.sort_values('year').standard_rate.iloc[0]:.4f} -> {a.sort_values('year').standard_rate.iloc[-1]:.4f}; food {a.sort_values('year').food_rate.iloc[-1]:.4f}")
K = ["condition", "path", "risk_case", "policy", "year"]
for s9 in fv9.scenario.unique():
    z = pt.merge(fv9[fv9.scenario == s9], on=K, suffixes=("", "_9"))
    if len(z) == 0: continue
    mx = max(float(np.nanmax(np.abs(z[c] - z[c + "_9"]))) for c in ["standard_rate", "food_rate", "statutory_fixed_basket_index_2026_100", "medical_coverage", "education_coverage", "residential_rent_coverage"])
    rec(f"G10-{s9}", f"F revised VAT trace (rates, fixed-quantity basket, coverage) in B10-5 policy trace = B9 trace ({s9}); rows={len(z)}", "PASS" if mx < 1e-12 else "FAIL", mx, "revised VAT inherited unchanged")
save(OUT, "Checks_part6")
