"""Check the fixed BF and EA diagnostic summaries separately from Work runs."""
import sys
from pathlib import Path

import pandas as pd

ea, bank, out = map(Path, sys.argv[1:])
effects=pd.read_csv(ea/"Effect_Decomposition.csv")
interaction=effects.both-effects.E_only-effects.A_only
trace=pd.read_csv(bank/"Decision_Trace_2034_2040.csv")
bf=trace.loc[trace.case.eq("BF")]
pd_gap=bf.default_prob_used-.001
loan_gap=bf.exp_net_return_loan-(.0061-.0056-.001*.5/5)
bond_gap=bf.exp_net_return_bond-(.00698-.0056)
rows=[]
for name, values in (("EA_interaction_decomposition",interaction-effects.interaction_both_minus_sum),
                     ("BF_floor_probability",pd_gap),("BF_booked_margin_net_expected_loss",loan_gap),
                     ("BF_booked_bond_margin",bond_gap)):
    finite=values.dropna()
    maximum=finite.abs().max()
    rows.append(dict(check=name, count=len(finite), max_abs=maximum,
                     status="PASS" if len(finite) and maximum<=1e-8 else "DIFFERENCE",
                     scope="CLAUDE_FIXED_SUMMARY"))
pd.DataFrame(rows).to_csv(out,index=False)
