#!/usr/bin/env python3
"""apply_divbracket.py <stage>: add the default-OFF dividend-limit bracketing to a built research stage."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
p = stage / "AgentYear.py"
text = p.read_text()


def sub(old, new):
    global text
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)


sub("""            good_guess = None
            for i in range(1, __import__("M25B").iteration_limit(1801 if hh_trial_restart else 401)):
""", """            good_guess = None
            divbracket = None   # M-25f follow-up (default OFF): solver only, see M25DivBracket
            if os.getenv("SPE_M25F_DIVBRACKET") == "1" and native_credit and os.getenv("SPE_FIN_DIVIDEND_CASH") == "OWN":
                from M25DivBracket import DividendBracket
                divbracket = DividendBracket(credit_offset+6, TOL)
            for i in range(1, __import__("M25B").iteration_limit(1801 if hh_trial_restart else 401)):
                if divbracket and i == 401:
                    divbracket.reset()
""")
sub("""                if cash_delivery and year == 2049 and os.getenv("SPE_S1_DELIVERY_RETRY") == "DAMPED":
""", """                bracketed = divbracket.step(i, guess, errors) if divbracket else None
                if bracketed is not None:
                    guess = bracketed
                    history[-1]["m25f_div_bracket"] = 1
                elif cash_delivery and year == 2049 and os.getenv("SPE_S1_DELIVERY_RETRY") == "DAMPED":
""")
p.write_text(text)
shutil.copy(Path(__file__).with_name("M25DivBracket.py"), stage / "M25DivBracket.py")
print("applied", p)
