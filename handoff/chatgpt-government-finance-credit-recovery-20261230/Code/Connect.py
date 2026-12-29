"""Research overlay on the pinned Work stage plus Claude recovery patch."""
from pathlib import Path
import sys

stage = Path(sys.argv[1])


def replace(name, before, after):
    path = stage / name
    source = path.read_text()
    if source.count(before) != 1:
        raise ValueError((name, before, source.count(before)))
    path.write_text(source.replace(before, after))


replace("Research_Recovery.py", "BANK = {}",
'''FX_BUDGET = os.getenv("SPE_RESEARCH_ROW_FX_STOCK", "")
FX_BUDGET = float(FX_BUDGET) if FX_BUDGET else None
if FX_BUDGET is not None and (not math.isfinite(FX_BUDGET) or FX_BUDGET < 0.):
    raise ValueError("SPE_RESEARCH_ROW_FX_STOCK must be a finite nonnegative stock")
BANK = {}''')
replace("Research_Recovery.py", "    cap = capacity(year, stock)\n",
'''    cap = capacity(year, stock)
    if FX_BUDGET is not None:
        cap = min(cap, max(0., opening.get("research_row_fx_cash", FX_BUDGET)))
''')
replace("NativeROWFunding.py", '            result["fx_converted"] = done\n',
'''            if RR.FX_BUDGET is not None:
                fx_open = opening.get("research_row_fx_cash", RR.FX_BUDGET)
                fx_close = fx_open - bought_fx
                if fx_close < -TOL:
                    raise ValueError(("ROW foreign settlement above liquid stock", fx_open, bought_fx))
                closing["research_row_fx_cash"] = max(0., fx_close)
                result["fx_foreign_cash"] = dict(row_fx_cash_open=fx_open,
                    row_fx_cash_paid=bought_fx, row_fx_cash_close=closing["research_row_fx_cash"],
                    row_fx_cash_gap=fx_open-bought_fx-closing["research_row_fx_cash"])
            result["fx_converted"] = done
''')
replace("NativeROWFunding.py", '    result["row_funding"].update(result.get("fx_report", {}))\n',
'''    result["row_funding"].update(result.get("fx_report", {}))
    result["row_funding"].update(result.get("fx_foreign_cash", {}))
''')

replace("NativeSector.py", "    return hh,nfc\n",
'''    if os.getenv("SPE_RESEARCH_GOV_DEMAND", "") == "ON":
        # The accepted opening unpaid position reduces the willingness to hold
        # government paper. These are scenario parameters in annual units.
        arrears = sum(claim["out"] for claim in opening["arrears"]
                      if claim["payer"] == "GOV")
        risk = arrears / max(nominal, 1.)
        coupon = float(os.getenv("SPE_RESEARCH_GOV_QUOTE", ".00698"))
        if not 0. <= coupon <= .2:
            raise ValueError("invalid government demand quote")
        preference = min(1., coupon / (.00698 * (1. + risk)))
        hh = min(max(0., opening["dep"]["HH"] - hh_floor) * .05, hh * preference)
        nfc *= preference
    return hh,nfc
''')

replace("Research_Recovery.py",
        "        written = min(written, headroom / .5)          # 50% of the face is already provisioned\n",
        '''        # The inherited treatment subtracts the full face from equity.
        # Bound that same debit by full headroom when the revised rule is selected.
        safe = os.getenv("SPE_RESEARCH_WRITEOFF_FULL_CAP", "") == "ON"
        written = min(written, headroom if safe else headroom / .5)
''')
