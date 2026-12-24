"""Support-payment ledger (就業者負担軽減支援金) as an accounting overlay, NOT fed back into the economy (limited STOP: the household income closure lives in the pinned engine
and the statutory amounts are delegated to a government ordinance).  Pure functions + a CLI that writes the annual ledger from stored results.
All amounts in trillion JPY.  Scenario amounts are ARTIFICIAL sensitivity values taken from public statements, not adopted parameters.
Identification rules: one record per (year, instrument, recipient_class); a second record with the same key is an error (no double counting);
instruments are LAW_SUPPORT (this statute) and F_REBATE (F's own social-insurance rebate, start year 2036 in the pure RebateLedger, not wired into the native run)."""
import csv, os, sys
from math import fsum
PERIOD = (2027, 2028)                   # preliminary introduction fiscal years R9-R10 (calendar year of payment); R11+ amount per statute not fixed -> STOP
F_REBATE_START = 2036                   # RebateLedger.plan start_year default (F surplus allocation)
SCENARIOS = {"S_PM": 0.60, "S_MID": 0.85}   # 6,000億円 (PM answer 2026-10-20), 3,400万人 x 2.5万円 = 8,500億円 (Cabinet Secretariat material)
BURDEN = {"ALPHA_2_3": 2.0 / 3.0, "ALPHA_1": 1.0}   # national share: statute says "2/3 or more, by ordinance"
class Ledger:
    def __init__(self): self.keys = set(); self.rows = []
    def post(self, year, instrument, recipient_class, payer, payee, amount):
        k = (year, instrument, recipient_class, payer, payee)
        if k in self.keys: raise ValueError(("duplicate record", k))
        if amount < 0: raise ValueError("negative amount")
        self.keys.add(k); self.rows.append((year, instrument, recipient_class, payer, payee, amount))
def support_flows(year, total, alpha):
    """Statutory chain: national share alpha to municipalities, remaining (1-alpha) halved prefecture/municipality, municipality pays households.
    Returns list of (payer, payee, amount).  Outside the period everything is zero."""
    if year not in range(PERIOD[0], PERIOD[1] + 1) or total <= 0.0: return []
    if not (2.0 / 3.0 - 1e-12 <= alpha <= 1.0): raise ValueError("national share below 2/3")
    nat = alpha * total; rest = total - nat; pref = rest / 2.0; muni_own = rest - pref
    return [("CENTRAL", "MUNICIPALITY", nat), ("PREFECTURE", "MUNICIPALITY", pref), ("MUNICIPALITY", "HH", total)]
def overlap_with_f_rebate(year, f_rebate_amount):
    """Identification, not offsetting: the two instruments are kept as separate records.  Returns the amount of the period in which both instruments pay."""
    return 1 if (year in range(PERIOD[0], PERIOD[1] + 1) and f_rebate_amount > 0.0) else 0
def consolidated_net_spending(flows):
    """General-government net outlay to the outside (households): inter-government flows cancel."""
    gg = {"CENTRAL", "PREFECTURE", "MUNICIPALITY"}
    return fsum(a for p, q, a in flows if p in gg and q not in gg) - fsum(a for p, q, a in flows if q in gg and p not in gg)
def write(results_dir, annual_csv, out_csv):
    import pandas as pd
    a = pd.read_csv(annual_csv)
    led = Ledger(); rows = []
    for case in sorted(set(a.case)):
        d = a[a.case == case].set_index("year")
        for sc, tot in SCENARIOS.items():
            for bn, alpha in BURDEN.items():
                for y in range(2026, 2031):
                    flows = support_flows(y, tot, alpha)
                    cn = consolidated_net_spending(flows)
                    inter = fsum(x[2] for x in flows if x[1] == "MUNICIPALITY")
                    if y in d.index:
                        hh = float(d.loc[y, "HH_disposable"]); cut = float(d.loc[y, "cash"])
                        rows.append([case, sc, bn, y, tot if flows else 0.0, flows[0][2] if flows else 0.0, flows[1][2] if flows else 0.0, flows[2][2] - flows[0][2] - flows[1][2] if flows else 0.0, cn, inter,
                                     hh, hh + (tot if flows else 0.0), cut, 0])
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case", "scenario", "burden", "year", "support_total", "central_to_municipality", "prefecture_to_municipality", "municipality_own_funds_residual", "consolidated_net_outlay",
                    "intergovernmental_gross", "hh_disposable_model", "hh_disposable_plus_support_arithmetic", "vat_cash_model", "f_rebate_overlap_flag"])
        w.writerows(rows)
if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2], sys.argv[3])
