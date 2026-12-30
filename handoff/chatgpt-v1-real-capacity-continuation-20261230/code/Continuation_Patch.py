"""Separate effective labor inputs and add a cash-based ROW bidding scenario."""
from pathlib import Path
import sys

stage = Path(sys.argv[1])

def edit(name, pairs):
    path = stage / name
    code = path.read_text()
    for old, new in pairs:
        if code.count(old) != 1:
            raise ValueError((name, old, code.count(old)))
        code = code.replace(old, new)
    path.write_text(code)

edit("AgentYear.py", [
    ('capacity=cap,formation_real=invest,depreciation_real=dep,labor=labor,',
     'capacity=cap,formation_real=invest,depreciation_real=dep,labor=labor,\n'
     '                               capacity_effective_labor=caprow["labor"],\n'
     '                               capacity_labor_index=caprow["labor_index"],\n'
     '                               capacity_technology=caprow["technology"],\n'
     '                               capacity_disruption=caprow["disruption"],'),
])
edit("NativeROWFunding.py", [
    ('RESEARCH_FA not in ("", "CA", "ORDERS")', 'RESEARCH_FA not in ("", "CA", "ORDERS", "CASH_BIDS")'),
    ('raise ValueError("SPE_RESEARCH_ROW_FA must be CA and needs SPE_ROW_FA")',
     'raise ValueError("research ROW bids require FA funding mode")\n'
     'CASH_BID_SHARE = float(os.getenv("SPE_RESEARCH_ROW_CASH_BID_SHARE", ".02"))\n'
     'if not 0. <= CASH_BID_SHARE <= 1.:\n'
     '    raise ValueError("ROW cash bid share outside [0,1]")'),
    ('        if RESEARCH_FA == "ORDERS":',
     '        if RESEARCH_FA == "CASH_BIDS":\n'
     '            wish = max(0., opening.get("hh_foreign_demand_prior", 0.))\n'
     '            bids = {k: free_by[k] * CASH_BID_SHARE for k in HOLDERS}\n'
     '            bids["HH"] = min(wish, free_by["HH"])\n'
     '            limit = fsum(bids.values())\n'
     '            within = (("hh_demand_prior", wish), ("fa_limit", limit),\n'
     '                      ("hh_bid", bids["HH"]), ("nfc_bid", bids["NFC"]), ("fin_bid", bids["FIN"]))\n'
     '        elif RESEARCH_FA == "ORDERS":'),
    ('fx_face=stock + bought_fx,',
     'fx_face=fsum(b.face for b in successor if b.currency == "FX"),'),
])
