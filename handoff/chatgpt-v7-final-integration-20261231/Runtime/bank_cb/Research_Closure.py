"""Research only (default OFF).  Parameters of Closure_Patch."""
import math
import os

HQLA = os.getenv("SPE_RESEARCH_HQLA_UNENCUMBERED", "") == "ON"
GOV_RATE = os.getenv("SPE_RESEARCH_GOV_RATE", "")
GOV_RATE = float(GOV_RATE) if GOV_RATE else None
HQLA_REALIZABLE_SHARE = float(os.getenv("SPE_RESEARCH_HQLA_REALIZABLE", "1"))
FX_ASSET_RATE = float(os.getenv("SPE_RESEARCH_FX_ASSET_RATE", "0"))
FX_ASSET_TENOR = int(os.getenv("SPE_RESEARCH_FX_ASSET_TENOR", "0"))
if not (0 <= HQLA_REALIZABLE_SHARE <= 1 and 0 <= FX_ASSET_RATE <= .1
        and 0 <= FX_ASSET_TENOR <= 100):
    raise ValueError("invalid liquidity or FX contract assumption")
IMPORT_FX = float(os.getenv("SPE_RESEARCH_IMPORT_FX", "0") or 0.)
if (GOV_RATE is not None and not 0. <= GOV_RATE <= .1) or not 0. <= IMPORT_FX <= 1.:
    raise ValueError("research closure switches out of range")


def effective_rate(base, year):
    if GOV_RATE is None:
        return base
    from NativeDebtRoll import SHARE
    return GOV_RATE - (GOV_RATE - base) * (1. - SHARE) ** max(0, year - 2026)


def import_settlement(result, deps, financing, successor, cohort_rows, fx_cash):
    """Banks sell FX claims to importers; returns (amount, imports paid)."""
    imports = math.fsum(row[5] for key in ("ledger", "repayments") for row in result.get(key, ())
                        if row[2] == "ROW" and "import_content" in row[3])
    held = [i for i, b in enumerate(successor) if b.currency == "FX" and b.holder == "FIN" and b.face > 0.]
    face = math.fsum(successor[i].face for i in held)
    cap = result.get("rowcap_clearing") or {}
    # ROW deposits that the capacity rule restricts are not available (upper bound of what finalize will restrict)
    held_back = (cap.get("restriction_open", 0.) + cap.get("excluded_cash", 0.)
                 + math.fsum(row[5] for row in result.get("repayments", ()) if row[2] == "ROW" and row[1] != "ROW"))
    q = max(0., min(IMPORT_FX * imports, face, deps["ROW"] - held_back - 1e-9))
    if q <= 1e-10:
        return 0., imports
    from dataclasses import replace
    left = q
    for i in held:
        a = min(left, successor[i].face)
        if a <= 0.:
            break
        bond = successor[i]
        successor[i] = replace(bond, face=bond.face - a)
        rest = a
        for row in cohort_rows:
            if row["currency"] == "FX" and row["holder"] == "FIN" and row["origin"] == bond.origin and row["closing"] > 0.:
                b = min(rest, row["closing"])
                row["principal_due"] += b
                row["principal_paid"] += b
                row["closing"] -= b
                rest -= b
        if rest > 1e-8:
            raise ValueError(("FX claim sale without a matching cohort", rest))
        left -= a
    deps["ROW"] -= q
    financing["ROW"] = financing.get("ROW", 0.) - q
    return q, imports
