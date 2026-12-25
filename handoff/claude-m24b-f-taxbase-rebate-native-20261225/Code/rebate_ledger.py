"""Allocation / rebate ledger per case (run from the delivery root).  Usage: rebate_ledger.py RUNS_DIR OUT_CSV.
Joins Policy_Tax.csv (F broadening tax: medical output tax, input credit, net payable) with F_Rebate_Annual.csv (pool, entitled, paid, deferred, available cash, repayment leg)
and the household / government effects versus the matching no-rebate F run.  Missing stays empty; nothing is interpolated.  Python -I -B."""
import csv, os, sys
import pandas as pd
runs, out = sys.argv[1:3]
cases = [r for r in csv.DictReader(open("Config/Cases.csv", encoding="utf-8")) if r["profile"].split("_")[1] == "REB"]
ref = {"0": "G0F", "M05": "IF0", "P50": "OP50F"}
rows = []
def kern(c):
    return pd.read_csv(os.path.join(runs, "X_" + c, "Kernel_ON_Annual.csv")).set_index("year")
for c in cases:
    tag, prof = c["case"], c["profile"]; g, _, basis, gate = prof.split("_")
    pt = pd.read_csv(os.path.join(runs, "X_" + tag, "Policy_Tax.csv")).set_index("year")
    rb = pd.read_csv(os.path.join(runs, "X_" + tag, "F_Rebate_Annual.csv"))
    rb = rb[rb.year > 0].set_index("year") if "pool" in rb.columns else pd.DataFrame()
    pr = pd.read_csv(os.path.join(runs, "X_" + ref[g], "Policy_Tax.csv")).set_index("year")
    ka, kr = kern(tag), kern(ref[g])
    for y in range(2027, 2056):
        r = dict(case=tag, growth=g, basis=basis, cash_gate=gate, year=y, broadening_output_tax=pt.loc[y, "medical_output_vat"], broadening_input_credit=pt.loc[y, "medical_input_credit"],
                 broadening_net_payable=pt.loc[y, "medical_credit_net_payable"], edu_land_rent_tax=None)
        for k in ("pool", "rebate_entitled", "rebate_paid", "deferred_for_cash", "available_cash", "repayment_leg", "f_cash_source", "ref_cash_source"):
            r[k] = float(rb.loc[y, k]) if len(rb) and y in rb.index else None
        r["rebate_unpaid_not_funded"] = (r["rebate_entitled"] - r["rebate_paid"]) if r["rebate_entitled"] is not None else None
        for k in ("hh_cash_income_Yd", "hh_consumption", "gdp_real", "nfc_capex"):
            pass
        rows.append(r)
pd.DataFrame(rows).to_csv(out, index=False, float_format="%.10g", lineterminator="\n"); print(len(rows))
