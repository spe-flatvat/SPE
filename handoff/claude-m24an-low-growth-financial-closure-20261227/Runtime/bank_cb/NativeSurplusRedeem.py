"""M24ag: common (SQ / F / N3) use of accumulated government cash to reduce refunding at maturity.  Default OFF.

SPE_GOV_SURPLUS_REDEEM = M<months>   required cash buffer in months of the previous year's central+local cash disbursements.
                                     No legal or policy basis for the buffer is established: it is a declared sensitivity.
Redeemable(t) = max(0, GOV deposits(t-1 close) - GOV unpaid claims(t-1 close) - buffer(t)), capped at the face amount that
matures in year t (SHARE x opening bonds, NativeDebtRoll assumption).  Bonds are not called before maturity: the government
refunds only (matured - redeemed).  Only information committed at the end of t-1 is used (no same-year circularity).
M24ah: the central bank and insurers hold bonds inside the consolidated FIN sector and their redemption mechanics are not
modelled (their identified holdings stay constant), so they are assumed to roll over.  The redemption is therefore also capped
so that the pro-rata FIN part never exceeds the bank's own bonds (less the largest possible same-year bank sale to households).
The central / local split of the fiscal debt follows their opening debt.  Social-security funds are never used."""
import os
from math import fsum
import NativeDebtRoll
from NativeAsset import SALE_SHARE


def months():
    v = os.getenv("SPE_GOV_SURPLUS_REDEEM", "")
    if not v:
        return None
    if v not in ("M0", "M1", "M3"):
        raise ValueError("SPE_GOV_SURPLUS_REDEEM must be M0, M1, M3 or unset")
    if os.getenv("SPE_F_REPAY") or (os.getenv("SPE_F_REBATE") and not os.getenv("SPE_F_ALLOC")):   # M24ak: SPE_F_ALLOC reserves its cash first
        raise ValueError("common surplus redemption is not defined together with the F rebate / repayment candidates (no double use)")
    return int(v[1:])


def quote(year, cash_state, cash_result, debt_central, debt_local, m, holders=None, reserved_cash=0.0, reserved_maturity=0.0):
    dep = float(cash_state["dep"]["GOV"])
    unpaid = fsum(x["out"] for x in cash_state["arrears"] if x["payer"] == "GOV")
    disb = float(cash_result["annual"]["cash_out_GOV"])
    buffer = m / 12.0 * disb
    free = max(0.0, dep - unpaid - buffer - reserved_cash)   # M24ak: cash already committed to the F allocation is not used twice
    stock = debt_central + debt_local
    maturing = NativeDebtRoll.SHARE * stock
    cap = float("inf")
    if holders is not None:
        bank, fin, total = holders
        cap = max(0.0, bank - SALE_SHARE * fin) * total / fin if fin > 0 else 0.0
    q = min(free, max(0.0, maturing - reserved_maturity), max(0.0, cap - reserved_maturity))
    qc = q * debt_central / stock if stock > 0 else 0.0
    return dict(year=year, buffer_months=m, deposit_open=dep, unpaid_open=unpaid, disbursement_prior=disb, buffer=buffer,
                redeemable=free, maturing=maturing, holder_cap=cap, holder_cap_binds=cap < min(free, maturing), redemption=q, redemption_central=qc, redemption_local=q - qc,
                refunding_after=maturing - reserved_maturity - q)
