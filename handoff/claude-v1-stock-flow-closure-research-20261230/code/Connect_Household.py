"""Apply risk to the funded H3 household order while preserving native clearing."""
from pathlib import Path
import sys

stage = Path(sys.argv[1])
p = stage / "CashBridge.py"
source = p.read_text()
anchor = '            result["household_choice"] = choice\n'
insert = '''            if os.getenv("SPE_RESEARCH_GOV_HH_RISK", "") == "ON":
                from household import bond_purchase
                unpaid = math.fsum(c["out"] for c in opening["arrears"] if c["payer"] == "GOV")
                risk = unpaid / max(nominal, 1.)
                quote = float(os.getenv("SPE_RESEARCH_GOV_QUOTE", ".00698"))
                if not 0. <= quote <= .2:
                    raise ValueError("invalid government demand quote")
                multiplier = min(1., quote / (.00698 * (1. + risk)))
                wish = choice["wish"] * multiplier
                choice.update(bond_purchase(wish, plan["offer"], hh_cash, choice["investable"]),
                              research_gov_risk=risk, research_gov_quote=quote,
                              research_gov_multiplier=multiplier)
'''
if "import math\n" not in source:
    insert = insert.replace("                unpaid = math.fsum", "                from math import fsum\n                unpaid = fsum")
if source.count(anchor) != 1:
    raise ValueError("H3 order anchor")
p.write_text(source.replace(anchor, insert + anchor))
