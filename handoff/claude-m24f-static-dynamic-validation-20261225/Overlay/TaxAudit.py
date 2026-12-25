"""M24f: common consumption-tax audit record (observation only), the SAME columns for SQ, F and N3.  Default OFF (SPE_TAX_AUDIT unset).
One row per accepted year, written from the values the engine already committed; nothing is fed back into the model.
The decomposition itself is done outside the engine (Code/decompose.py) with an independently written rate table."""
import math, os
COLUMNS = ("year", "policy", "base_mode", "cf_tax", "cf_price", "rate_std", "rate_food", "price_factor", "gross", "ident_tax", "held",
           "base_adjust", "removed", "moved", "broad_output", "broad_credit", "medical_net", "accrued", "cash", "unpaid", "old_cash")


def enabled():
    v = os.getenv("SPE_TAX_AUDIT", "")
    if v not in ("", "ON"): raise ValueError("SPE_TAX_AUDIT must be ON or unset")
    return v == "ON"


def row(year, policy, rates, price_factor, held, tv, cash_tax, cbi, fbi):
    b = tv["cbt"] or tv["fbt"]
    if cbi is not None: mode, cft, cfp = "COMMON_" + cbi.mode, cbi.cf_tax or "ON", cbi.cf_price or "ON"
    elif fbi is not None: mode, cft, cfp = "M24C_EDU", "ON", "NONE"
    else: mode, cft, cfp = "NONE", "NONE", "NONE"
    s = lambda k: math.fsum(x.get(k, 0.0) for x in b["rows"]) if b else 0.0
    out = s("output_tax")
    return dict(year=year, policy=policy, base_mode=mode, cf_tax=cft, cf_price=cfp, rate_std=rates[0], rate_food=rates[1],
                price_factor=price_factor, gross=tv["gross"], ident_tax=tv["vat"]["total"], held=held, base_adjust=tv["base_adjust"],
                removed=b["removed"] if b else 0.0, moved=b["moved"] if b else 0.0, broad_output=out, broad_credit=s("input_credit"),
                medical_net=tv["medical_vat"], accrued=math.fsum(r["accrued"] for r in cash_tax),
                cash=math.fsum(r["cash"] for r in cash_tax), unpaid=math.fsum(r["unpaid"] for r in cash_tax),
                old_cash=math.fsum(r["old_cash"] for r in cash_tax))
