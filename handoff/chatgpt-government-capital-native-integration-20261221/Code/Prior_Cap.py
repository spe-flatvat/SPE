"""Bridge the two replayed SQ debt paths with the existing fiscal and market outputs."""
from pathlib import Path
import sys

import pandas as pd

folder = Path(sys.argv[1])
fiscal = pd.read_csv(folder/"Fiscal_Cap_Annual.csv",float_precision="round_trip")
anchor, opening = (fiscal[fiscal.series.eq(s)].set_index("year") for s in ("SQ_ANCHOR","SQ_BS"))
cols = """nominal_gdp frame_cap_nominal net_need offer ordinary_issuance net_issuance above_frame
          unabsorbed unraised gg_primary_balance gg_net_interest gg_uncovered_need gg_debt
          gg_debt_change bank_choice_approved""".split()
result = anchor[cols].add_prefix("anchor_").join(opening[cols].add_prefix("bs_"))
result = result.join((anchor[cols]-opening[cols]).add_prefix("delta_"))
result["market_decomposition_residual"] = result.delta_ordinary_issuance-result.delta_offer+result.delta_unabsorbed
result["debt_decomposition_residual"] = result.delta_gg_debt_change-result.delta_net_issuance
for check in ("market_decomposition_residual","debt_decomposition_residual"):
    assert result.loc[2027:,check].abs().max()<1e-8
result.to_csv(folder/"Prior_SQ_Cap_Decomposition.csv")
