from math import isclose
from StagedNFC import opening_application, execute, bridge
from opcash import build_both
from workingcap import fund_chain

opening = opening_application(prior=([25.], 45., 8., 2.), opening=20., floor=12., scheduled=10.)
assert opening["credit_request"] == 28.
for actual, award in ((30., 10.), (123., 40.), (-20., 200.)):
    inputs = dict(opening=20., restricted=0., floor=12., commitments=9., operating_cash=actual,
                  maintenance=45., expansion=8., legacy_room=2., approval=award)
    actual_plan = fund_chain(**inputs)
    result, requested = execute(inputs, actual_plan, opening)
    assert requested == 28.
    assert result["usable_new_approval"] <= min(award, requested, actual_plan["credit_request"])
    assert result["investment_budget"] == (actual_plan["investment_self_funds"]
                                            + 2. + result["usable_new_approval"])
    if actual < 0:
        assert result["investment_self_funds"] == 0.
assert opening_application(prior=([float("nan")], 45., 8., 2.), opening=20.,
                           floor=12., scheduled=10.) is None
original = [("NFC", "FIN", "interest", 9.), ("ROW", "NFC", "exports", 20.),
            ("HH", "NFC", "consumption_incl_vat", 10.), ("NFC", "FIN", "capex_purchase", 10.)]
result = {"ledger": [(2044,*line, line[-1]-3.) for line in original],
          "repayments": [(2044,"ROW","NFC","exports",2043,2.)]}
summary, rows = bridge(original, result, 3.)
assert len(rows) == 4 and summary["gap_by_original_accrual"] == 2.
assert summary["residual_outside_raw_bridge"] == 1.
assert sum(r["current_gap"] for r in rows if r["excluded_current"]) == 0.
ledger = dict(sales=42., purchases=14., wages=6., depreciation=3., interest=2., tax=1.,
              credit_sales=8., credit_purch=5., old_collect=6., old_pay=2.)
account = build_both(ledger)
assert isclose(account["direct"], account["indirect"], abs_tol=1e-8)
print("PASS opening information isolation, future cash/approval perturbation, funding bounds, gap, direct/indirect")
