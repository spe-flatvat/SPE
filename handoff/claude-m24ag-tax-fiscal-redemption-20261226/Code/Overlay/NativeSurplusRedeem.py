"""M24ag: common (SQ / F / N3) use of accumulated government cash to reduce refunding at maturity.  Default OFF.

SPE_GOV_SURPLUS_REDEEM = M<months>   required cash buffer in months of the previous year's central+local cash disbursements.
                                     No legal or policy basis for the buffer is established: it is a declared sensitivity.
Redeemable(t) = max(0, GOV deposits(t-1 close) - GOV unpaid claims(t-1 close) - buffer(t)), capped at the face amount that
matures in year t (SHARE x opening bonds, NativeDebtRoll assumption).  Bonds are not called before maturity: the government
refunds only (matured - redeemed).  Only information committed at the end of t-1 is used (no same-year circularity).
The central / local split of the fiscal debt follows their opening debt.  Social-security funds are never used."""
import os
from math import fsum
import NativeDebtRoll


def months():
    v = os.getenv("SPE_GOV_SURPLUS_REDEEM", "")
    if not v:
        return None
    if v not in ("M0", "M1", "M3"):
        raise ValueError("SPE_GOV_SURPLUS_REDEEM must be M0, M1, M3 or unset")
    if os.getenv("SPE_F_REPAY") or os.getenv("SPE_F_REBATE"):
        raise ValueError("common surplus redemption is not defined together with the F rebate / repayment candidates (no double use)")
    return int(v[1:])


def quote(year, cash_state, cash_result, debt_central, debt_local, m):
    dep = float(cash_state["dep"]["GOV"])
    unpaid = fsum(x["out"] for x in cash_state["arrears"] if x["payer"] == "GOV")
    disb = float(cash_result["annual"]["cash_out_GOV"])
    buffer = m / 12.0 * disb
    free = max(0.0, dep - unpaid - buffer)
    stock = debt_central + debt_local
    maturing = NativeDebtRoll.SHARE * stock
    q = min(free, maturing)
    qc = q * debt_central / stock if stock > 0 else 0.0
    return dict(year=year, buffer_months=m, deposit_open=dep, unpaid_open=unpaid, disbursement_prior=disb, buffer=buffer,
                redeemable=free, maturing=maturing, redemption=q, redemption_central=qc, redemption_local=q - qc,
                refunding_after=maturing - q)
