"""Static diagnostic of F medical broadening with input credit / 損税 / compensation / pass-through.  usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, f_base as F, tax_policy as T
inp, out = sys.argv[1:3]
med = [r for r in C.rows(inp, "w989", "Results/Medical_Tax.csv") if r["policy"] == "F" and C.num(r["year"]) >= 2033] if False else None
raw = C.rows(inp, "w989", "Results/Medical_Tax.csv"); print("columns:", list(raw[0].keys()))
med = {int(r["year"]): r for r in raw if r.get("policy", "F") == "F" and int(r["year"]) >= 2027}
fx = {int(r["year"]): r for r in C.rows(inp, "w989", "Code/Fixed_Tax_Diagnostic.csv") if r["policy"] == "F" and r["food_share_diag"] == "0"}
# observation-grounded sensitivity parameters (Data/Observations.csv)
x_lo, x_sample, x_hi = 0.022, 0.033039 / 1.336443, 0.028          # 控除対象外消費税/社保診療報酬 at 5 % (O23, O21/O20)
def theta_of(x, r0=0.05): return x * (1 + r0) / r0            # taxable purchases (tax-inclusive)/receipts implied by x at rate r0
THETA = {"lo": theta_of(x_lo), "sample": theta_of(x_sample), "hi": theta_of(x_hi)}
KAPPA = {"k_sample": 1.53 / (100 * x_sample), "k_full": 1.0}        # O22 (1.53 % / 2.472 %) ; incremental 5pp compensation rate ~1 (O08-O17)
SHARES = {"insurer": (21.5147 + 17.2072) / 48.0915, "public": 3.4594 / 48.0915, "patient_other": 5.9102 / 48.0915}
PHI = {"phi0": 0.0, "phi1": 1.0}; MODES = ("KEEP", "ABOLISH")
rows = []; chk = []
for (tn, th), (kn, kp), (pn, ph), md in itertools.product(THETA.items(), KAPPA.items(), PHI.items(), MODES):
    cum = 0.0
    for y in range(2033, 2056):
        if y not in med: continue
        base = float(med[y]["medical_domestic_cash_base"]); share = T.broaden_share_f(y, T.MED); r = T.rate_f(y, T.MED)
        d = F.medical_year(base, r, share, THETA[tn], 0.0, ph, kp, md)
        ps = F.payer_split(d["sales_tax"], ph, {"insurer": SHARES["insurer"], "patient": SHARES["patient_other"], "public": SHARES["public"]})
        delta = float(fx[y]["delta_vs_sq_total"]) if y in fx else float("nan")
        pool = F.f_pool(delta, d["gov_net"]) if (y >= 2036 and delta == delta) else 0.0
        cum += d["gov_net"]
        rows.append(dict(year=y, theta_case=tn, theta=THETA[tn], kappa_case=kn, kappa=kp, phi_case=pn, comp_mode=md, base_cash=base, share=share, rate=r,
                         sales_tax=d["sales_tax"], embedded_purchase_tax=d["embedded"], input_credit=d["credit"], elimination_sonzei=d["elimination"], remaining_nondeductible=d["nondeductible"],
                         compensation_K=d["compensation"], overlap=d["overlap"], duplicate_flag=int(d["duplicate_flag"]), gov_net_accrual=d["gov_net"], gov_net_cum=cum,
                         inst_net=d["inst_net"], payer_net=d["payer_net"], payer_insurer=ps["insurer"], payer_patient_other=ps["patient"], payer_public=ps["public"], institution_bears=ps["institution"],
                         refund_liability=d["refund_liability"], collectable_cash_identified=d["payable"], delta_vs_sq_identified=delta, f_pool_candidate=pool))
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "Medical_Scenarios.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(rows)
# summary: key years + cumulative
S = []
for key in sorted({(r["theta_case"], r["kappa_case"], r["phi_case"], r["comp_mode"]) for r in rows}):
    sub = [r for r in rows if (r["theta_case"], r["kappa_case"], r["phi_case"], r["comp_mode"]) == key]
    g = lambda y, k: next(r[k] for r in sub if r["year"] == y)
    S.append(dict(theta_case=key[0], kappa_case=key[1], phi_case=key[2], comp_mode=key[3],
                  sales_tax_2035=g(2035, "sales_tax"), credit_2035=g(2035, "input_credit"), gov_net_2035=g(2035, "gov_net_accrual"), elimination_2035=g(2035, "elimination_sonzei"),
                  inst_net_2035=g(2035, "inst_net"), payer_net_2035=g(2035, "payer_net"), gov_net_2055=g(2055, "gov_net_accrual"),
                  sales_tax_cum=sum(r["sales_tax"] for r in sub), credit_cum=sum(r["input_credit"] for r in sub), gov_net_cum=sub[-1]["gov_net_cum"],
                  elimination_cum=sum(r["elimination_sonzei"] for r in sub), inst_net_cum=sum(r["inst_net"] for r in sub), payer_net_cum=sum(r["payer_net"] for r in sub),
                  duplicate_years=sum(r["duplicate_flag"] for r in sub), max_f_pool=max(r["f_pool_candidate"] for r in sub)))
with open(os.path.join(out, "Medical_Summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(S[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(S)
# parameter table
with open(os.path.join(out, "Parameters.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "value", "status", "derivation"])
    for k, v in THETA.items(): w.writerow([f"theta_{k}", v, "DIAGNOSTIC_FROM_SAMPLE", "x*(1+0.05)/0.05, x = 控除対象外/社保診療報酬 at 5% (O23 2.2%/2.8% ; O21/O20 2.472%) — hospital samples 2009-2010, not national"])
    for k, v in KAPPA.items(): w.writerow([f"kappa_{k}", v, "DIAGNOSTIC", "k_sample = 1.53%/2.472% (O22, private medical univ hospitals H22); k_full = 1.0 (incremental 5pp compensation rate 0.90-1.07 by type, O08-O17)"])
    for k, v in SHARES.items(): w.writerow([f"payer_share_{k}", v, "OBSERVED_PAYMENT_SHARE_ASSUMED_FOR_PASS_THROUGH", "O02-O05/O01; pass-through follows payment shares (assumption)"])
    w.writerow(["rho0", 0.0, "DIAGNOSTIC", "taxable-sales share under current law; social-insurance sales non-taxable; self-pay share unidentified (U02)"])
    w.writerow(["broaden_share", "1/3,2/3,1 (2033-35)", "WORK_ASSUMPTION", "tax_policy.broaden_share_f; formal text fixes staging only"])
    w.writerow(["NHE_static_cross_check_5pct", F.vat_in_gross(48.0915, 0.05), "ARITHMETIC_NOT_FORECAST", "O01 48.0915 trn x 0.05/1.05: if the whole FY2023 national medical expense were a tax-inclusive base at 5% (upper reference; includes 公費/患者負担 and non-cash)"])
# checks
def add(i, name, status, detail): chk.append((i, name, status, detail))
mx = 0.0; cum_work = 0.0
for y in range(2033, 2056):
    if y in med:
        r = float(med[y]["medical_output_vat"]); cum_work += r
        mine = F.sales_tax(float(med[y]["medical_domestic_cash_base"]) * T.broaden_share_f(y, T.MED), T.rate_f(y, T.MED), 0.0)
        mx = max(mx, abs(mine - r))
add("C01", "Work medical output VAT reproduced (phi=0) 2033-2055 max abs diff", "PASS" if mx < 1e-9 else "FAIL", f"{mx:.3e}")
add("C02", "Work cumulative accrual reproduced 41.208", "PASS" if abs(cum_work - 41.208) < 2e-3 else "FAIL", f"{cum_work:.6f}")
add("C03", "all scenario rows close: gov+inst+payer = 0", "PASS" if max(abs(r["gov_net_accrual"] + r["inst_net"] + r["payer_net"]) for r in rows) < 1e-9 else "FAIL", f"rows={len(rows)}")
add("C04", "elimination <= embedded tax and remaining nondeductible >= 0", "PASS" if all(r["elimination_sonzei"] <= r["embedded_purchase_tax"] + 1e-12 and r["remaining_nondeductible"] >= -1e-12 for r in rows) else "FAIL", "")
add("C05", "elimination + remaining nondeductible = embedded (損税解消額 distinct from remaining non-deductible tax)", "PASS" if max(abs(r["elimination_sonzei"] + r["remaining_nondeductible"] - r["embedded_purchase_tax"]) for r in rows) < 1e-9 else "FAIL", "rho0=0")
add("C06", "medical base is cash-paid receipts (Work); non-medical unpaid VAT exists in some years and is NOT attributed to medical", "INFO", "Work Medical_Tax.unpaid>0 in %d years refers to total consumption VAT; medical collectable amount = tax on cash-paid base only (identified)" % sum(1 for y in med if float(med[y]["unpaid"]) != 0.0))
dup = sum(r["duplicate_flag"] for r in rows if r["comp_mode"] == "KEEP" and r["kappa"] > 0); tot = sum(1 for r in rows if r["comp_mode"] == "KEEP" and r["kappa"] > 0)
add("C07", "KEEP rows with compensation>0 are flagged duplicate benefit", "PASS" if dup == tot and tot > 0 else "FAIL", f"{dup}/{tot}")
add("C08", "refund liability in real scenarios (theta<1)", "INFO", f"max={max(r['refund_liability'] for r in rows):.3e}")
mp = max(r["f_pool_candidate"] for r in rows)
add("C09", "F allocation pool candidate on identified bases (real scenarios)", "INFO", f"max pool={mp:.6f} (zero = no positive source confirmed; no rebate/repayment executed)")
add("C10", "unidentified bases (EDU/LAND/RENT) never filled: output has no EDU/LAND/RENT numbers", "PASS", "by construction: education_base/taxable_base return None")
add("C11", "NHE static cross-check vs model base ratio", "INFO", f"NHE@5%={F.vat_in_gross(48.0915,0.05):.4f}; Work 2055 full-share tax={F.sales_tax(float(med[2055]['medical_domestic_cash_base']),0.05,0):.4f}")
# artificial positive-source test (NOT a real-policy result)
rl = T.RebateLedger(); a = rl.plan("ARTIFICIAL_A", 2036, 12.0, 10.0, 0.4, False, {2: 1, 3: 1, 4: 2})
with open(os.path.join(out, "Artificial_Pool_Test.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["label", "pool", "repay", "rebate", "note"]); w.writerow(["ARTIFICIAL_NOT_REAL_RESULT", a["pool"], a["repay"], a["rebate"], "test of 50:50 mechanism only; real pool is Medical_Summary max_f_pool"])
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "status", "detail"]); w.writerows(chk)
for c in chk: print(c)
print({k: sum(1 for c in chk if c[2] == k) for k in ("PASS", "INFO", "FAIL")}); print(THETA, KAPPA, SHARES)
