"""Hand-vector tests.  Every expected value below was derived BY HAND and written before f_base.py was first executed."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f_base as F
import tax_policy as T
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except ValueError: return True
    return False
# V1 sales tax on tax-inclusive receipts with price pass-through phi:  T = r*S0/(1+r-phi*r)
ok("V1a phi0 105@5% ->5", near(F.sales_tax(105, .05, 0), 5.0))
ok("V1b phi1 105@5% ->5.25 (gross 110.25, 110.25*.05/1.05)", near(F.sales_tax(105, .05, 1), 5.25))
ok("V1c phi bounds rejected", raises(F.sales_tax, 105, .05, 1.2) and raises(F.sales_tax, -1, .05, 0))
# V2 embedded tax of taxable purchases
ok("V2 210@5% -> 10", near(F.embedded_tax(210, .05), 10.0))
# V3 return: payable vs refund liability, never netted silently
r = F.vat_return(5, 10); ok("V3a T5 C10 -> refund 5 payable 0", near(r["payable"], 0) and near(r["refund_liability"], 5) and near(r["net"], -5))
r = F.vat_return(5, 2); ok("V3b T5 C2 -> payable 3", near(r["payable"], 3) and near(r["refund_liability"], 0))
# V4 mixed purchases / taxable ratio / 損税 elimination vs non-deductible remainder
ok("V4a rho(.1, 1/3)=.4", near(F.taxable_ratio(.1, 1/3), .4)); ok("V4b rho(.1,1)=1", near(F.taxable_ratio(.1, 1.0), 1.0))
m = F.input_credit_split(110, .10, rho0=.1, share=0.0)     # E=10
ok("V4c current: credit 1 nondeductible 9 elimination 0", near(m["credit"], 1) and near(m["nondeductible"], 9) and near(m["elimination"], 0))
m = F.input_credit_split(110, .10, rho0=.1, share=1/3)     # rho=.4
ok("V4d partial: credit 4, elimination 3, remaining nondeductible 6", near(m["credit"], 4) and near(m["elimination"], 3) and near(m["nondeductible"], 6))
m = F.input_credit_split(110, .10, rho0=.1, share=1.0)
ok("V4e full: credit 10, elimination 9, remaining 0", near(m["credit"], 10) and near(m["elimination"], 9) and near(m["nondeductible"], 0))
# V5 compensation overlap
c = F.compensation_overlap(6.0, 9.0, "KEEP"); ok("V5a keep: overlap 6 flagged, net after dedup 3", near(c["overlap"], 6) and c["duplicate_flag"] and near(c["net_inst_dedup"], 3) and near(c["payer_saving"], 0))
c = F.compensation_overlap(6.0, 9.0, "ABOLISH"); ok("V5b abolish: net 3, payer saving 6, no flag", near(c["net_inst_dedup"], 3) and near(c["payer_saving"], 6) and not c["duplicate_flag"])
c = F.compensation_overlap(0.0, 9.0, "KEEP"); ok("V5c no compensation: no overlap", near(c["overlap"], 0) and not c["duplicate_flag"] and near(c["net_inst_dedup"], 9))
ok("V5d bad mode rejected", raises(F.compensation_overlap, 1, 1, "X"))
# V6 pass-through split
p = F.payer_split(5.0, .4, dict(insurer=.6, patient=.1, public=.3))
ok("V6a payers 2.0 = ins 1.2 pat .2 pub .6; institution bears 3.0", near(p["insurer"], 1.2) and near(p["patient"], .2) and near(p["public"], .6) and near(p["institution"], 3.0))
ok("V6b shares must sum to 1", raises(F.payer_split, 5.0, .4, dict(insurer=.6, patient=.1, public=.1)))
# V7 asset transfer / real-estate classes
ok("V7a land transfer is ASSET_TRANSFER", F.classify_real_estate("LAND_TRANSFER") == "ASSET_TRANSFER" and F.classify_real_estate("RES_RENT") == "SERVICE" and F.classify_real_estate("BIZ_RENT") == "SERVICE")
ok("V7b asset transfer adds nothing to GDP/consumption", near(F.consumption_addition("LAND_TRANSFER", 100), 0) and near(F.consumption_addition("RES_RENT", 100), 100))
ok("V7c tax base of land transfer: unidentified / included / excluded", F.taxable_base("LAND_TRANSFER", 100, None) is None and near(F.taxable_base("LAND_TRANSFER", 100, True), 100) and near(F.taxable_base("LAND_TRANSFER", 100, False), 0))
ok("V7d unknown class rejected", raises(F.classify_real_estate, "XYZ"))
# V8 education
ok("V8a edu base = tuition+incidental (public cost not a sale)", near(F.education_base(10, 2, 5), 12))
ok("V8b missing tuition -> unidentified None", F.education_base(None, 2, 5) is None)
# V9 ledger via TaxLedger on category MED
L = T.TaxLedger(); a = L.accrue("i1", T.MED, 105, 105, 0, .05); ok("V9a cash 105@5%: accrued 5 remit 5 unpaid 0", near(a["accrued"], 5) and near(a["cash_remit"], 5) and near(a["unpaid"], 0))
a = L.accrue("i2", T.MED, 105, 63, 42, .05); ok("V9b credit fulfilment 63/42: remit 3 unpaid 2", near(a["cash_remit"], 3) and near(a["unpaid"], 2))
a = L.accrue("i3", T.MED, 0, 0, 0, .05); ok("V9c undelivered accrues 0", near(a["accrued"], 0))
a = L.accrue("i4", T.MED, 105, 105, 0, .05, kind="OLD_DEBT_COLLECTION"); ok("V9d old debt accrues 0", near(a["accrued"], 0))
ok("V9e duplicate invoice rejected", raises(L.accrue, "i1", T.MED, 105, 105, 0, .05))
# V10 refund ledger: liability vs payment, no automatic funding
R = F.RefundLedger(); R.claim("f1", 5.0)
ok("V10a cap 3 pays 3, remaining 2", near(R.pay("f1", 3.0), 3.0) and near(R.outstanding("f1"), 2.0))
ok("V10b cap 10 pays only remaining 2, nothing created", near(R.pay("f1", 10.0), 2.0) and near(R.outstanding("f1"), 0.0))
ok("V10c duplicate claim rejected / negative cap rejected", raises(R.claim, "f1", 1.0) and raises(R.pay, "f1", -1))
R2 = F.RefundLedger(); R2.claim("f2", 4.0); ok("V10d zero cap leaves liability (not deleted)", near(R2.pay("f2", 0.0), 0.0) and near(R2.outstanding("f2"), 4.0))
# V11 medical-year composition: base 105 @5% share 1, theta .5 (P=52.5), rho0 0, phi 0, kappa .4
y = F.medical_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, kappa=.4, comp_mode="ABOLISH")
ok("V11a T=5 E=2.5 credit=2.5 net gov 2.5", near(y["sales_tax"], 5) and near(y["embedded"], 2.5) and near(y["credit"], 2.5) and near(y["gov_net"], 2.5))
ok("V11b compensation K=1.0, institution -3.5, payers +1.0", near(y["compensation"], 1.0) and near(y["inst_net"], -3.5) and near(y["payer_net"], 1.0))
ok("V11c closure gov+inst+payer = 0", near(y["gov_net"] + y["inst_net"] + y["payer_net"], 0))
y = F.medical_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, kappa=.4, comp_mode="KEEP")
ok("V11d keep: inst -2.5, overlap 1.0 flagged", near(y["inst_net"], -2.5) and near(y["overlap"], 1.0) and y["duplicate_flag"] and near(y["gov_net"] + y["inst_net"] + y["payer_net"], 0))
y = F.medical_year(105, .05, 1/3, theta=.5, rho0=0.0, phi=0.0, kappa=0.0, comp_mode="KEEP")   # taxable sales 35; purchases are the whole base: P=52.5, E=2.5, rho=1/3
ok("V11e share 1/3: T=35*.05/1.05=1.6667, credit 2.5/3=.8333, remaining nondeductible 1.6667", near(y["sales_tax"], 35*.05/1.05) and near(y["credit"], 2.5/3) and near(y["nondeductible"], 2.5*2/3))
y = F.medical_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=1.0, kappa=0.0, comp_mode="KEEP")
ok("V11f phi=1: T=5.25, payers pay all, institution = credit only", near(y["sales_tax"], 5.25) and near(y["payer_net"], -5.25) and near(y["inst_net"], 2.5 + 0.0))
# V12 OFF / zero source / double commit / refund when credit exceeds tax
y = F.medical_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, kappa=.4, comp_mode="ABOLISH", on=False)
ok("V12a OFF -> everything zero", all(near(v, 0) for k, v in y.items() if isinstance(v, float)))
y = F.medical_year(105, .05, 1.0, theta=3.0, rho0=0.0, phi=0.0, kappa=0.0, comp_mode="KEEP")   # P=315, E=15 > T=5
ok("V12b credit>tax -> refund liability 10, payable 0", near(y["refund_liability"], 10) and near(y["payable"], 0))
rl = T.RebateLedger(); p0 = rl.plan("P0", 2036, 0.0, 0.0, 0.0, False, {2: 1, 3: 1, 4: 2})
ok("V12c zero positive source -> pool 0, all flow amounts zero", near(p0["pool"], 0) and all(near(x[2], 0) for x in p0["flows"]))
p1 = T.RebateLedger().plan("P1", 2036, 12.0, 10.0, 0.4, False, {2: 1, 3: 1, 4: 2})
ok("V12d ARTIFICIAL positive source 12-10-0.4: pool 1.6 repay .8 rebate .8", near(p1["pool"], 1.6) and near(p1["repay"], .8) and near(p1["rebate"], .8))
rl2 = T.RebateLedger(); rl2.plan("P2", 2036, 12.0, 10.0, 0.4, False, {2: 1, 3: 1, 4: 2}); ok("V12e double commit rejected", raises(rl2.plan, "P2", 2036, 12.0, 10.0, 0.4, False, {2: 1, 3: 1, 4: 2}))
# V13 pool from net medical: delta vs SQ negative stays zero
ok("V13a pool = max(0, delta+med_net)", near(F.f_pool(-7.97, 1.0), 0) and near(F.f_pool(-0.5, 1.0), 0.5))
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else None
    npass = sum(1 for _, c, _ in res if c)
    for n, c, d in res: print(("PASS " if c else "FAIL ") + n + ((" | " + d) if d else ""))
    print(f"{npass}/{len(res)} PASS")
    if out:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["test", "result", "detail"]); [w.writerow([n, "PASS" if c else "FAIL", d]) for n, c, d in res]
    sys.exit(0 if npass == len(res) else 1)
