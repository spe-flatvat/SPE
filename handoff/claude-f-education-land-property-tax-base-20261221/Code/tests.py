"""Hand-vector tests.  Expected values were derived BY HAND and written before edu_re_base.py was first executed.
usage: tests.py <inputs_dir> [out_csv]   (inputs needed only for the SNA cell vectors)"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edu_re_base as E, f_base as F, tax_policy as T, common as C
from fulfilment import Session
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except ValueError: return True
    return False
inp = sys.argv[1] if len(sys.argv) > 1 else None
# W1 classification (existing law status x F class)
ok("W1a tuition exempt now -> new base candidate", E.tx_class("EDU_TUITION") == ("EXEMPT_NOW", "NEW_BASE"))
ok("W1b juku taxable now -> already in base", E.tx_class("EDU_JUKU") == ("TAXABLE_NOW", "ALREADY_IN_BASE"))
ok("W1c public school = nonmarket; subsidy not consideration", E.tx_class("EDU_PUBLIC_NONMARKET")[1] == "NONMARKET" and E.tx_class("EDU_SUBSIDY")[1] == "SUBSIDY")
ok("W1d residential rent exempt->new; business rent taxable->already; imputed rent non-transaction", E.tx_class("RES_RENT") == ("EXEMPT_NOW", "NEW_BASE") and E.tx_class("BIZ_RENT")[1] == "ALREADY_IN_BASE" and E.tx_class("IMPUTED_RENT")[1] == "NON_TRANSACTION")
ok("W1e land transfer asset transfer; new building taxable now (already); financial excluded", E.tx_class("LAND_TRANSFER")[1] == "ASSET_TRANSFER" and E.tx_class("BLDG_NEW") == ("TAXABLE_NOW", "ALREADY_IN_BASE") and E.tx_class("FIN")[1] == "EXCLUDED_FINANCIAL")
ok("W1f unknown rejected", raises(E.tx_class, "XYZ"))
# W2 new qualifying base from a category total
ok("W2a new_base(100,30,20,10)=40", near(E.new_base(100, 30, 20, 10), 40))
ok("W2b any unidentified component -> None (not zero)", E.new_base(100, None, 20, 10) is None and E.new_base(None, 0, 0, 0) is None)
ok("W2c components above total rejected", raises(E.new_base, 100, 80, 30, 0))
# W3 overlap with the existing identified VAT base
a = E.overlap_increment(105, .05, False); ok("W3a not in existing: tax 5, duplicate 0", near(a["lo"], 5) and near(a["hi"], 5) and near(a["duplicate_removed"], 0))
a = E.overlap_increment(105, .05, True); ok("W3b already in existing aggregate: increment 0, duplicate removed 5", near(a["lo"], 0) and near(a["hi"], 0) and near(a["duplicate_removed"], 5))
a = E.overlap_increment(105, .05, None); ok("W3c unknown: interval [0,5], flagged unidentified", near(a["lo"], 0) and near(a["hi"], 5) and a["status"] == "UNIDENTIFIED_OVERLAP" and a["duplicate_removed"] is None)
ok("W3d base None -> None", E.overlap_increment(None, .05, False) is None)
# W4 staging 2033-35
a = E.staged_increment(105, 2033, T.EDU, False); ok("W4a 2033 share 1/3: 35*.05/1.05", near(a["hi"], 35 * .05 / 1.05))
ok("W4b 2032 zero, 2035 full 5.0, 2040 full 5.0", near(E.staged_increment(105, 2032, T.EDU, False)["hi"], 0) and near(E.staged_increment(105, 2035, T.EDU, False)["hi"], 5) and near(E.staged_increment(105, 2040, T.EDU, False)["hi"], 5))
ok("W4c in-existing 2040 -> 0, duplicate 5", near(E.staged_increment(105, 2040, T.RENT, True)["hi"], 0) and near(E.staged_increment(105, 2040, T.RENT, True)["duplicate_removed"], 5))
# W5 transaction ledger
L = T.TaxLedger()
a = E.accrue_sale(L, "e1", "EDU_TUITION", 105, 105, 0, .05, None); ok("W5a tuition cash 105@5%: accrued 5 remit 5", near(a["accrued"], 5) and near(a["cash_remit"], 5) and near(a["unpaid"], 0))
a = E.accrue_sale(L, "e2", "EDU_TUITION", 105, 63, 42, .05, None); ok("W5b finite credit fulfilment 63/42: remit 3 unpaid 2", near(a["cash_remit"], 3) and near(a["unpaid"], 2))
a = E.accrue_sale(L, "e3", "EDU_TUITION", 0, 0, 0, .05, None); ok("W5c undelivered accrues 0", near(a["accrued"], 0))
a = E.accrue_sale(L, "e4", "EDU_TUITION", 105, 105, 0, .05, None, kind_flow="OLD_DEBT_COLLECTION"); ok("W5d old-debt collection accrues 0", near(a["accrued"], 0))
ok("W5e duplicate invoice rejected", raises(E.accrue_sale, L, "e1", "EDU_TUITION", 105, 105, 0, .05, None))
a = E.accrue_sale(L, "j1", "EDU_JUKU", 105, 105, 0, .05, None); ok("W5f juku: no NEW tax (already in base)", near(a["accrued"], 0) and a["class"] == "ALREADY_IN_BASE")
for i, k in enumerate(["EDU_PUBLIC_NONMARKET", "EDU_SUBSIDY", "IMPUTED_RENT", "FIN", "BLDG_NEW", "BIZ_RENT"]):
    a = E.accrue_sale(L, f"x{i}", k, 105, 105, 0, .05, None); ok(f"W5g {k}: no new tax", near(a["accrued"], 0))
a = E.accrue_sale(L, "l1", "LAND_TRANSFER", 105, 105, 0, .05, None); ok("W5h land transfer, policy undecided: no accrual, unidentified", near(a["accrued"], 0) and a["status"] == "UNIDENTIFIED_POLICY")
a = E.accrue_sale(L, "l2", "LAND_TRANSFER", 105, 105, 0, .05, True); ok("W5i land transfer, policy includes: tax 5 but consumption addition 0", near(a["accrued"], 5) and near(F.consumption_addition("LAND_TRANSFER", 105), 0))
a = E.accrue_sale(L, "l3", "LAND_TRANSFER", 105, 105, 0, .05, False); ok("W5j land transfer, policy excludes: 0", near(a["accrued"], 0))
a = E.accrue_sale(L, "r1", "RES_RENT", 105, 105, 0, .05, None); ok("W5k residential rent accrues (service, new base)", near(a["accrued"], 5))
# W6 sector year with input credit and refund
y = E.sector_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, in_existing=False)
ok("W6a T5 credit2.5 net2.5 elimination 2.5", near(y["sales_tax"], 5) and near(y["credit"], 2.5) and near(y["gov_net"], 2.5) and near(y["elimination"], 2.5))
y = E.sector_year(105, .05, 1.0, theta=None, rho0=0.0, phi=0.0, in_existing=False)
ok("W6b theta unidentified: sales tax 5, credit/net None (not zero)", near(y["sales_tax"], 5) and y["credit"] is None and y["gov_net"] is None)
y = E.sector_year(105, .05, 1.0, theta=3.0, rho0=0.0, phi=0.0, in_existing=False)
ok("W6c credit 15 > tax 5: refund liability 10", near(y["refund_liability"], 10) and near(y["payable"], 0))
y = E.sector_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, in_existing=True)
ok("W6d in existing aggregate: all zero, duplicate removed 5", near(y["sales_tax"], 0) and near(y["credit"], 0) and near(y["duplicate_removed"], 5))
y = E.sector_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, in_existing=None)
ok("W6e overlap unknown: sales tax interval [0,5]", near(y["sales_tax_lo"], 0) and near(y["sales_tax"], 5) and y["status"] == "UNIDENTIFIED_OVERLAP")
y = E.sector_year(None, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, in_existing=False)
ok("W6f base unidentified -> all None", y["sales_tax"] is None and y["gov_net"] is None)
y = E.sector_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=0.0, in_existing=False, on=False)
ok("W6g OFF -> zero", near(y["sales_tax"], 0) and near(y["gov_net"], 0))
y = E.sector_year(105, .05, 1.0, theta=.5, rho0=0.0, phi=1.0, in_existing=False)
ok("W6h price pass-through phi=1: T=5.25 (buyers pay), closure gov+inst+buyer=0", near(y["sales_tax"], 5.25) and near(y["gov_net"] + y["inst_net"] + y["payer_net"], 0))
# W7 refund ledger / trial-commit-discard / pool
R = F.RefundLedger(); R.claim("r", 5.0); ok("W7a refund limited by cash cap, liability remains", near(R.pay("r", 3.0), 3.0) and near(R.outstanding("r"), 2.0))
s = Session({"tax": 0.0}); s.trial(); s.state["tax"] = 5.0; s.discard(); ok("W7b discard restores", near(s.state["tax"], 0.0))
s.trial(); s.state["tax"] = 5.0; tok = s.commit(); ok("W7c commit keeps; double commit token rejected", near(s.state["tax"], 5.0) and raises(s.commit_token, tok))
ok("W7d pool zero when identified delta negative", near(E.pool_from_identified(-7.97, 0.9, 0.3), 0) and near(E.pool_from_identified(-0.5, 0.9, 0.3), 0.7))
ok("W7e unidentified new-base contributions are not added to the pool", near(E.pool_from_identified(-1.0, None, None), 0) and near(E.pool_from_identified(0.4, None, 0.1), 0.5))
# W8 SNA original cells (hand-read from the xlsx before the first run of this module) in 10 billion yen -> trillion
if inp:
    p = C.path(inp, "wabc", "Sources/2024s12n_jp.xlsx")
    v = lambda c: E.sna_cell(p, c)
    ok("W8a AF17 education services 2024 = 7.0073", near(v("AF17"), 7.0073)); ok("W8b AF11 housing/utilities = 89.1527", near(v("AF11"), 89.1527))
    ok("W8c AF24 owner-occupied imputed rent = 58.4627", near(v("AF24"), 58.4627)); ok("W8d AF13 health = 12.1564; AF19 insurance/finance = 19.9173", near(v("AF13"), 12.1564) and near(v("AF19"), 19.9173))
    ok("W8e rows 8..20 sum to AF22 335.2523 (hand sum 335252.3)", near(sum(v(f"AF{r}") for r in range(8, 21)), 335.2523, 1e-6) and near(v("AF22"), 335.2523))
    ok("W8f labels: A17 education services, A24 imputed rent", "教育サービス" in E.sna_label(p, "A17") and "帰属家賃" in E.sna_label(p, "A24"))
if __name__ == "__main__":
    out = sys.argv[2] if len(sys.argv) > 2 else None
    npass = sum(1 for _, c, _ in res if c)
    for n, c, d in res: print(("PASS " if c else "FAIL ") + n + ((" | " + d) if d else ""))
    print(f"{npass}/{len(res)} PASS")
    if out:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["test", "result", "detail"]); [w.writerow([n, "PASS" if c else "FAIL", d]) for n, c, d in res]
    sys.exit(0 if npass == len(res) else 1)
