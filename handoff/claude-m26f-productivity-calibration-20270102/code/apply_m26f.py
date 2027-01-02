"""Apply the SPE M-26f research switches to a copy of the M-26e research stage.

    python3 -I -B apply_m26f.py <stage dir>

Only M26D.py changes.  Every switch unset = the M-26d/M-26e formulas, bit for bit.

  SPE_M26F_LSBOOK=EFFECT  the capital term and the ordinary investment rule leave out only the part of the
                          labour-saving stock that receives the labour effect (s_eff), not the whole book stock.
  SPE_M26F_LSBASE=MARKET  the labour-saving target uses the same output base as the effect itself (previous
                          year's market capacity), not real GDP, which includes imputed rent.
  SPE_M26F_LSLAG=1        the labour effect starts one year later (stock of the previous year opening).
"""
import sys
from pathlib import Path


def patch(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"expected exactly one match: {old!r} ({text.count(old)})")
    return text.replace(old, new)


path = Path(sys.argv[1]) / "M26D.py"
src = path.read_text(encoding="utf-8")

src = patch(src, '''def active():
    return any(''', '''def _choice(name, value):
    raw = os.getenv(name, "")
    if raw not in ("", value):
        raise ValueError(name + " must be " + value + " or unset")
    return raw == value


def held_stock(st):
    """Part of capital that is taken out of the capital term."""
    if _choice("SPE_M26F_LSBOOK", "EFFECT"):
        return min(st["s_eff"], st["s_acct"])
    return st["s_acct"]


def active():
    return any(''')

src = patch(src, '''    st = start(year)
    st["phi"] = augmentation(st["s_eff"], 580.0 * market)
''', '''    st = start(year)
    st["mbase"] = 580.0 * market
    stock = st["s_eff"]
    if _choice("SPE_M26F_LSLAG", "1"):
        stock = STATE.get(year - 1, {}).get("s_eff", 0.0)
    st["phi"] = augmentation(stock, 580.0 * market)
''')

src = patch(src, '''((kp - st["s_acct"]) / kp) ** capital_exp''', '''((kp - held_stock(st)) / kp) ** capital_exp''')

src = patch(src, '''        work = LABOUR_SHARE * float(annual[-1]["real_gdp"])
        target = ''', '''        output_base = float(annual[-1]["real_gdp"])
        if _choice("SPE_M26F_LSBASE", "MARKET"):
            previous = STATE.get(year - 1, {}).get("mbase")
            output_base = previous if previous is not None else output_base * (1.0 - market_share_rent)
        work = LABOUR_SHARE * output_base
        CTX.update(output_base=output_base)
        target = ''')

src = patch(src, '''    held = start(CTX["year"])["s_acct"]
''', '''    held = held_stock(start(CTX["year"]))
''')

src = patch(src, '''               M26D_wage_premium=st["wage"], M26D_ability_to_pay=CTX.get("ability_to_pay", 1.0))
''', '''               M26D_wage_premium=st["wage"], M26D_ability_to_pay=CTX.get("ability_to_pay", 1.0))
    if any(os.getenv(name) for name in ("SPE_M26F_LSBOOK", "SPE_M26F_LSBASE", "SPE_M26F_LSLAG")):
        row.update(M26F_held_stock=held_stock(st), M26F_output_base=CTX.get("output_base", 0.0))
''')
path.write_text(src, encoding="utf-8")
print("applied M-26f")
