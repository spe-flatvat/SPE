"""Compare the exact pre-corporate in-kind run and reconstruct its focus years."""
import sys
from pathlib import Path
import pandas as pd

run, fixed, out = map(Path, sys.argv[1:])
load = lambda name: pd.read_csv(run/(name+".csv"),float_precision="round_trip",low_memory=False)
annual = load("Kernel_ON_Annual").set_index("year")
ref = pd.read_csv(fixed,float_precision="round_trip").query("case == 'RF_KIND'").set_index("year")
assert list(annual.index) == list(ref.index) == list(range(2026,2056))
keys = ["real_gdp","gdp_nominal","I_firm","capital_close","HH_disposable","gg_pb","gg_debt"]
delta = (annual[keys]-ref[keys]).stack()
assert (delta == 0.).all()
b = load("WorkingCap_Bridge").set_index("year")
assert (b.accepted_cash_gap-b.solver_cash_gap).abs().max() <= 1e-8
r = load("ROW_Funding").set_index("year")
b["row_nfc_coupon_outside_ledger"] = r.nfc_coupon.reindex(b.index,fill_value=0.)
b["unidentified_after_known_coupon"] = b.residual_outside_raw_bridge - b.row_nfc_coupon_outside_ledger
b.to_csv(out/"Reference_RF_KIND_Bridge.csv")
d = load("WorkingCap_Transactions")
d = d[d.year.isin([2041,2043,2044])]
d.to_csv(out/"Reference_RF_KIND_Transactions.csv",index=False)
focus = d[d.year.isin([2043,2044])].assign(net=lambda x: x.current_gap+x.old_gap)
change = focus.pivot_table(index=["payer","payee","item"],columns="year",values="net",
                           aggfunc="sum",fill_value=0.).rename(columns={2043:"gap_2043",2044:"gap_2044"})
change["delta_2044_minus_2043"] = change.gap_2044-change.gap_2043
change.reindex(change.delta_2044_minus_2043.abs().sort_values(ascending=False).index).to_csv(
    out/"Reference_RF_KIND_2043_44_Change.csv")
print(f"RF_KIND exact published macro values {len(delta)}/{len(delta)}; signed bridge computed for {len(b)} accepted years")
print(b.loc[[2043,2044]].to_string())
