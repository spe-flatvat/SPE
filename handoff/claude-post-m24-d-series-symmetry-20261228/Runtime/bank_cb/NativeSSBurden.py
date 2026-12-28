"""M24u: burden and relief of social insurance, connected both ways.  All default OFF, none adopted.

SPE_SS_PREMIUM_REVISION=R100 | R70   medical and care: last year's accrual shortfall is added to this year's financing.
                                     R100: all to premiums (household / employer halves).  R70: 30% from the national
                                     treasury (financed in the existing bond frame), 70% to premiums.
SPE_SS_COPAY=F20 | N55 | N50 | N50CAP
                                     effective patient share of medical cost: F to 20% over 2028-2035 (Owner ruling).
                                     N3 over 2033-2038.  N50 (M24ar mainline): the 50% window rate used as the share, with no
                                     high-cost ceiling relief (upper side).  N50CAP (M24ar sensitivity): 50% window rate with
                                     today's ceilings kept, 14.6% + 5.84 points = 20.4% (lower side; Code/copay_effective.py).
                                     N55: the M24u-M24aq diagnostic, kept for reproduction only.  No change in the use of care.
SPE_SS_COPAY_RETURN=KEEP             sensitivity: the funds keep the saving.  Unset: the saving goes back to the payers
                                     by the present financing mix (public money and premiums).
SPE_N3_PREMIUM_RELIEF=T30 | T40      N3 household relief, borrowing the F rates (diagnostic, treasury funded, from 2027).
SPE_SS_PENSION_REVISION=CASH | ACCR  M24v diagnostic (current law fixes the pension rate): pension and other schemes.
                                     CASH: add-on = last year-end unpaid that this year's reserve sale cannot cover.
                                     ACCR: add-on(t) = max(0, add-on(t-1) + accrued outlays - accrued receipts)(t-1).
SPE_SS_EMPLOYER_INCIDENCE=FIRM       the change in private employers' premiums stays with the firm (labour cost, profit);
                                     unset: the fixed model's full pass-through to cash wages.
"""
import os
from math import fsum

from NativeSSPolicy import RELIEF
import NativeSSBasis

SCHEMES = ("PEN", "MED", "LTC", "OTH")
PATIENT_NOW = 0.146                          # MHLW FY2023: effective benefit rate 85.4%
PUBLIC_OF_BENEFIT = 32.0 / 85.4              # same source: public 32.0 and premiums 53.4 of medical cost
COPAY = dict(F20=(0.20, 2028, 8), N55=(0.55, 2033, 6),
             N50=(0.50, 2033, 6), N50CAP=(0.204, 2033, 6))     # target, first year, years of linear phase-in
TREASURY = dict(R100=0.0, R70=0.3)
REVISION_FIRST = 2028                        # needs one year of the connected ledger composition (2027)


def _get(name, allowed):
    v = os.getenv(name, "")
    if v and v not in allowed:
        raise ValueError(f"{name} must be one of {tuple(allowed)} or unset")
    return v


def settings():
    s = dict(revision=_get("SPE_SS_PREMIUM_REVISION", TREASURY), copay=_get("SPE_SS_COPAY", COPAY),
             keep=_get("SPE_SS_COPAY_RETURN", ("KEEP",)), n3relief=_get("SPE_N3_PREMIUM_RELIEF", ("T30", "T40")),
             firm=_get("SPE_SS_EMPLOYER_INCIDENCE", ("FIRM",)),
             pension=_get("SPE_SS_PENSION_REVISION", ("CASH", "ACCR")))
    if s["pension"] and not s["revision"]:
        raise ValueError("SPE_SS_PENSION_REVISION needs SPE_SS_PREMIUM_REVISION (it sets the treasury share)")
    policy = os.getenv("SPE_NATIVE_TAX_POLICY", "")
    if s["copay"] and policy != {"F20": "F", "N55": "N3", "N50": "N3", "N50CAP": "N3"}[s["copay"]]:
        raise ValueError("SPE_SS_COPAY does not match the policy route")
    if s["n3relief"] and policy != "N3":
        raise ValueError("SPE_N3_PREMIUM_RELIEF applies to the N3 route only")
    if s["keep"] and not s["copay"]:
        raise ValueError("SPE_SS_COPAY_RETURN needs SPE_SS_COPAY")
    active = s["revision"] or s["copay"] or s["n3relief"]
    if s["firm"] and not (s["revision"] or s["copay"]):
        raise ValueError("employer incidence needs a change in employer premiums")
    if active and not (os.getenv("SPE_SS_LEDGER_BASIS") == "SNA_SS" and os.getenv("SPE_SS_TRANSFER_BASIS") == "OWN"
                       and os.getenv("SPE_CLOSURE") != "OFF"):
        raise ValueError("M24u switches need the M24s ledger composition and transfer switches")
    return s


def enabled():
    s = settings()
    return bool(s["revision"] or s["copay"] or s["n3relief"])


def other_schemes(year, previous_ledger, previous_total, arrears, reserve_draw):
    """M24v: pension / other revision, symmetric with MED / LTC.  Past arrears are never added twice."""
    rule, out = settings()["pension"], {}
    for k in ("PEN", "OTH"):
        name = "SS_" + k
        if rule == "ACCR":
            paid_out = fsum(a for _, p, q, _, a, _ in previous_ledger if p == name)
            received = fsum(a for _, p, q, _, a, _ in previous_ledger if q == name)
            out[k] = max(0.0, previous_total.get(k, 0.0) + paid_out - received)
        else:
            unpaid = fsum(x["out"] for x in arrears if x["payer"] == name)
            out[k] = max(0.0, unpaid - (reserve_draw if k == "PEN" else 0.0))
    return out


def apply(rules, year, revision_total, shares, hh_ratio, kappa=None, bridge=None):
    """Change the year's fiscal rows in place; return who pays how much more or less, by scheme."""
    s = settings()
    ss, central = rules["SOCIAL_SECURITY"], rules["CENTRAL"]
    base = fsum(v["social_contributions"] for v in rules.values())
    hh = dict.fromkeys(SCHEMES, 0.0)
    emp = dict.fromkeys(SCHEMES, 0.0)
    state = dict.fromkeys(SCHEMES, 0.0)
    revised = SCHEMES if s["pension"] else ("MED", "LTC")
    total = {k: (revision_total.get(k, 0.0) if s["revision"] else 0.0) for k in revised}
    theta = TREASURY.get(s["revision"], 0.0)
    for k, t in total.items():
        hh[k] += t * (1.0 - theta) / 2.0
        emp[k] += t * (1.0 - theta) / 2.0
        state[k] += t * theta
    medical, share, delta, public, premium = ss["medical"], PATIENT_NOW, 0.0, 0.0, 0.0
    inkind = NativeSSBasis.inkind_id()
    identified = 0.0
    if inkind == "REL":   # label only: growth unchanged, but the identified medical share enters the co-pay base
        identified = (float(shares.loc["MED", "inkind_market_share"]) * ss["other_benefits"] * (1.0 - kappa))
    if s["copay"]:
        target, first, years = COPAY[s["copay"]]
        share = PATIENT_NOW + (target - PATIENT_NOW) * min(1.0, max(0.0, (year - first + 1) / years))
        delta = (medical + identified) * (share - PATIENT_NOW) / (1.0 - PATIENT_NOW)
        ss["medical"] = medical - delta
        if not s["keep"]:
            public = delta * PUBLIC_OF_BENEFIT
            premium = delta - public
            state["MED"] -= public
            hh["MED"] -= premium / 2.0
            emp["MED"] -= premium / 2.0
    if bridge:   # M24ap (default OFF): redemption surcharge is a premium; disbursement less redemption is a public transfer
        for k in SCHEMES:
            x = bridge["surcharge"][k]
            hh[k] += x / 2.0
            emp[k] += x / 2.0
            state[k] += bridge["bridge"][k] - x
    policy = os.getenv("SPE_NATIVE_TAX_POLICY", "")
    name, first, fund = os.getenv("SPE_F_PREMIUM_RELIEF", ""), 2028, os.getenv("SPE_F_PREMIUM_FUND", "")
    if policy == "N3":
        name, first, fund = s["n3relief"], 2027, "STATE"
    relief = dict.fromkeys(SCHEMES, 0.0)
    if name and year >= first:
        for k in SCHEMES:
            relief[k] = RELIEF[name] * (base * hh_ratio * float(shares.loc[k, "contrib_share"]) + hh[k])
            hh[k] -= relief[k]
            if fund == "STATE":
                state[k] += relief[k]
    ss["social_contributions"] += fsum(hh.values()) + fsum(emp.values())
    moved = fsum(state.values())
    ss["transfer_in"] += moved
    central["transfer_out"] += moved
    row = dict(year=year, revision_total_MED=total["MED"], revision_total_LTC=total["LTC"], revision_treasury_share=theta,
               patient_share=share, medical_benefit_before=medical, patient_extra=delta, copay_public_return=public,
               copay_premium_return=premium, relief=fsum(relief.values()), base_contributions=base)
    if s["pension"]:
        row.update(revision_total_PEN=total["PEN"], revision_total_OTH=total["OTH"])
    if inkind:
        row.update(inkind_identified_medical=identified)
    for k in SCHEMES:
        row.update({"household_change_" + k: hh[k], "employer_change_" + k: emp[k], "treasury_change_" + k: state[k]})
    return row
