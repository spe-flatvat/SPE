"""Add a one-year central-government appropriation before the fiscal solver."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("stage", type=Path)
args = parser.parse_args()
path = args.stage / "AgentYear.py"
source = path.read_text()
anchor = '                rules={s:fq["components"](fa.loc[s],idx,"CENTRAL_ESTIMATE") for s in SCOPES}\n'
addition = '''                if year == 2035:
                    rules["CENTRAL"]["other_benefits"] += float(os.getenv("SPE_REAL_INCOME_PROBE", "0"))
                    rules["CENTRAL"]["net_fixed_capital"] += float(os.getenv("SPE_REAL_ORDER_PROBE", "0"))
'''
if source.count(anchor) != 1 or "SPE_REAL_INCOME_PROBE" in source:
    raise ValueError("Unexpected fixed AgentYear source")
path.write_text(source.replace(anchor, anchor + addition))
