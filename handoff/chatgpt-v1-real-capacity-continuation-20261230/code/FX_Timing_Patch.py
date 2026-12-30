"""Recycle eligible import receipts before the current claim-conversion window."""
from pathlib import Path
import sys

file = Path(sys.argv[1]) / "NativeROWFunding.py"
source = file.read_text()
before = '''            stock = fsum(b.face for b in successor if b.currency == "FX")
            done, wanted_fx, cap_fx = RR.convert(year, opening, closing, stock)'''
after = '''            import Research_Closure as RC
            fx_open = opening.get("research_row_fx_cash", RR.FX_BUDGET)
            sold_fx, imports_paid = (RC.import_settlement(result, deps, financing, successor, cohort_rows, fx_open)
                                     if RC.IMPORT_FX and RR.FX_BUDGET is not None else (0., 0.))
            stock = fsum(b.face for b in successor if b.currency == "FX")
            # This trade can replenish the ROW budget only with a bank FX
            # asset already held after scheduled servicing, before new issues.
            conversion_open = dict(opening, research_row_fx_cash=fx_open + sold_fx) if RR.FX_BUDGET is not None else opening
            done, wanted_fx, cap_fx = RR.convert(year, conversion_open, closing, stock)'''
old_tail = '''            import Research_Closure as RC
            sold_fx, imports_paid = (RC.import_settlement(result, deps, financing, successor, cohort_rows,
                                                          opening.get("research_row_fx_cash", RR.FX_BUDGET))
                                     if RC.IMPORT_FX and RR.FX_BUDGET is not None else (0., 0.))
            if RR.FX_BUDGET is not None:
                fx_open = opening.get("research_row_fx_cash", RR.FX_BUDGET)'''
if source.count(before) != 1 or source.count(old_tail) != 1:
    raise ValueError("FX timing anchors differ")
file.write_text(source.replace(before, after).replace(old_tail, "            if RR.FX_BUDGET is not None:"))
