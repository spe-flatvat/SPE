"""Generate test vectors with expected values computed by independent hand formulas (not by profit_bridge)."""
import json
def hand(x, p):
    ent = x["os_net"] + x["prop_rec"] - x["prop_paid_nondiv"]
    tax = x["tax_existing"] if p.get("tax_mode", "existing") == "existing" else p["tau"] * max(0., ent)
    at = ent - tax
    dd = x["div_existing"] if p.get("dist_mode", "existing") == "existing" else min(x["div_existing"], p.get("payout_cap", 1.) * max(0., at))
    ret = at - dd + x["transfers_net"]
    nc = x.get("noncash_in", 0.) - x.get("noncash_out", 0.)
    gs = ret + x["cfc_cash"] - nc
    ar = tax * (1 - p["tax_paid_ratio"]) if p.get("tax_paid_ratio") is not None else 0.
    room = gs + ar + dd; dp = min(dd, max(0., room)); inv = room - dp
    return dict(entrepreneurial_profit=ent, tax_accrued=tax, after_tax_profit=at, dividends_declared=dd, dividends_paid=dp, retention_accrual=ret, gross_saving_cash=gs, investable_funds=inv)
B = dict(os_net=60., prop_rec=50., prop_paid_nondiv=40., div_existing=30., tax_existing=20., transfers_net=-2., cfc_cash=70., capex=90.)
V = []
for name, kw, p in (("V1_profit_existing", {}, {}), ("V2_loss_existing", dict(os_net=-80.), {}), ("V3_profit_linked_binding", dict(os_net=-15.), dict(dist_mode="profit_linked", payout_cap=1.0)),
                    ("V4_diagnostic_noncash", dict(noncash_in=5., noncash_out=1.), dict(tax_mode="diagnostic", tau=0.2178)), ("V5_tax_arrears", {}, dict(tax_paid_ratio=0.8))):
    x = dict(B); x.update(kw); V.append(dict(name=name, input=x, params=p, expected=hand(x, p), tolerance=1e-9))
json.dump(V, open("Data/Profit_Bridge_Test_Vectors.json", "w"), ensure_ascii=False, indent=1)
