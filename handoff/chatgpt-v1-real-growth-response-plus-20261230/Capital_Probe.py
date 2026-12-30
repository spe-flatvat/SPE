"""Inject a one-off opening-stock diagnostic into a prepared research stage."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("stage", type=Path)
args = parser.parse_args()
path = args.stage / "AgentYear.py"
source = path.read_text()
anchor = "            opening=deepcopy(prod)\n"
addition = '''            stock_probe = float(os.getenv("SPE_REAL_STOCK_PROBE", "0")) if year == 2035 else 0.
            # Diagnostic other change in volume, with no payment or transaction.
            prod.capital += stock_probe
            state.Kc += stock_probe
'''
if source.count(anchor) != 1 or "SPE_REAL_STOCK_PROBE" in source:
    raise ValueError("Unexpected fixed AgentYear source")
path.write_text(source.replace(anchor, addition + anchor))
