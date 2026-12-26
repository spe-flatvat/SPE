"""M24s: base-year / accounting connections of the social security funds.  All default OFF, none adopted.

SPE_SS_LEDGER_BASIS=SNA_SS       the ledger composition of fund outlays comes from the fund sector's own fiscal items
                                 (cash benefits, market in-kind, operations) instead of general-government-wide
                                 cash / market ratios; the funds' transfer to government is netted, not paid as a benefit.
SPE_SS_SCHEME_COVERAGE=SS_FUNDS  scheme shares are computed over the systems that are social security funds only
                                 (general-budget programmes excluded); operations split by administration cost.
SPE_SS_TRANSFER_BASIS=OWN        the government-to-funds flow is the funds' own fiscal revenue net of contributions actually
                                 paid to them; it is no longer reduced by other government scopes' contributions.
SPE_SS_BRIDGE=BUDGET_LEVEL        (M24t, limited check) the funds' FY2026 anchor equals the FY2026 budget figures.
SPE_SS_BRIDGE=SAME_BASIS         FY2024->FY2026 bridge of pension, medical and contributions uses the same budget basis in
                                 both years (the fixed bridge divides a FY2026 budget figure by a FY2024 actual).
SPE_SS_RESIDUAL_INKIND=OTH       sensitivity (needs SNA_SS): in-kind not identified as medical / care goes to OTH.
"""
import os
from math import fsum
import pandas as pd

SCHEMES = ("PEN", "MED", "LTC", "OTH")
NOT_FUNDS = ("24.国家公務員恩給", "25.地方公務員恩給", "26.公衆衛生", "27.生活保護", "28.社会福祉", "29.雇用対策", "30.戦争犠牲者")
# MHLW "social security benefit and burden" budget basis, trillion yen (FY2024, FY2026)
BUDGET = dict(pension=(61.7, 63.7), medical=(42.8, 44.6), social_contributions=(80.3, 84.5))


def _switch(name, value):
    v = os.getenv(name, "")
    if v not in ("", value):
        raise ValueError(f"{name} must be {value} or unset")
    return v == value


def ledger_on(): return _switch("SPE_SS_LEDGER_BASIS", "SNA_SS")
def coverage_on(): return _switch("SPE_SS_SCHEME_COVERAGE", "SS_FUNDS")
def transfer_on(): return _switch("SPE_SS_TRANSFER_BASIS", "OWN")
def bridge_on():
    v = os.getenv("SPE_SS_BRIDGE", "")
    if v not in ("", "SAME_BASIS", "BUDGET_LEVEL"):
        raise ValueError("SPE_SS_BRIDGE must be SAME_BASIS, BUDGET_LEVEL or unset")
    return bool(v)
def residual_oth(): return _switch("SPE_SS_RESIDUAL_INKIND", "OTH")


def shares(default, root):
    if not coverage_on():
        return default
    e = pd.read_csv(root / "Data/SS_Scheme_Evidence_Cells.csv")
    S = e.pivot_table(index="sector", columns="field", values="value_trn", aggfunc="sum", sort=False).fillna(0.0)
    if not set(NOT_FUNDS) <= set(S.index):
        raise ValueError("programme list does not match the evidence cells")
    S = S.loc[S.index.difference(NOT_FUNDS, sort=False)]
    S["med_all"] = S.med + S.med_wa
    other = (S.ben_total - S.med_all - S.pen - S.ltc).clip(lower=0)
    ben = pd.DataFrame({"PEN": S.pen, "MED": S.med_all, "LTC": S.ltc, "OTH": other})
    w = ben.div(ben.sum(axis=1).replace(0, float("nan")), axis=0).fillna(0.0)
    w.loc[ben.sum(axis=1) == 0, "OTH"] = 1.0
    part = lambda col: pd.Series({f: float((col * w[f]).sum()) for f in SCHEMES})
    contrib = part(S.c_ins) + part(S.c_emp) + part(S.tr_in - S.tr_out)
    public = part(S.state) + part(S.oth_pub)
    cash = pd.Series(dict(PEN=float(S.pen.sum()), MED=0.0, LTC=0.0, OTH=float(S.unemp.sum() + S.fam.sum())))
    kind = pd.Series(dict(PEN=0.0, MED=float(S.med_all.sum()), LTC=float(S.ltc.sum()), OTH=0.0))
    out = pd.DataFrame(dict(contrib_share=contrib / contrib.sum(), public_share=public / public.sum(),
                            capital_share=part(S.cap_inc) / part(S.cap_inc).sum(), cash_benefit_share=cash / cash.sum(),
                            inkind_market_share=kind / kind.sum(), inkind_nonmarket_share=part(S.admin) / part(S.admin).sum()))
    return out.loc[default.index]


def bridge_anchor(anchor):
    """Replace the mixed actual/budget FY2024->FY2026 factors by same-basis budget factors."""
    if not bridge_on():
        return anchor
    d = anchor.copy()
    # fixed bridge: model = FY2024 SNA/ILO actual x (FY2026 budget / FY2024 actual); new = FY2024 actual x (FY2026 budget / FY2024 budget)
    old_actual = dict(pension=57.8528, medical=44.8055, social_contributions=83.0)
    old_budget26 = dict(pension=63.7, medical=44.6, social_contributions=84.5)
    level = os.getenv("SPE_SS_BRIDGE") == "BUDGET_LEVEL"
    for item, (b24, b26) in BUDGET.items():
        factor = (b26 / b24) / (old_budget26[item] / old_actual[item])
        if level:   # M24t check: the fund's FY2026 anchor equals the FY2026 budget figure itself
            factor = b26 / float(d.loc["SOCIAL_SECURITY", item])
        delta = float(d.loc["SOCIAL_SECURITY", item]) * (factor - 1.0)
        d.loc["SOCIAL_SECURITY", item] += delta          # funds only; the consolidated row carries the same delta
        d.loc["GENERAL_GOVERNMENT", item] += delta
    if level:   # care, and medical including the funds' share of the unidentified in-kind, at the FY2026 budget figures
        import CashBridge
        t = CashBridge.SHARES
        residual = float(d.loc["SOCIAL_SECURITY", "other_benefits"]) * (1.0 - cash_part_of_other())
        for item, target, scheme in (("medical", 44.6, "MED"), ("care", 14.3, "LTC")):
            value = target - float(t.loc[scheme, "inkind_market_share"]) * residual
            delta = value - float(d.loc["SOCIAL_SECURITY", item])
            d.loc["SOCIAL_SECURITY", item] = value
            d.loc["GENERAL_GOVERNMENT", item] += delta
    return d


def inkind_id():
    """M24v (default OFF): treatment of the in-kind the fiscal bridge left inside 'other benefits' (13.8 at FY2024)."""
    v = os.getenv("SPE_SS_INKIND_ID", "")
    if v not in ("", "REL", "GRW"):
        raise ValueError("SPE_SS_INKIND_ID must be REL, GRW or unset")
    if v and not ledger_on():
        raise ValueError("SPE_SS_INKIND_ID needs the SNA_SS composition")
    if v and residual_oth():
        raise ValueError("SPE_SS_INKIND_ID and SPE_SS_RESIDUAL_INKIND=OTH exclude each other")
    return v


def reclass_anchor(anchor, table):
    """GRW: move the artifact in-kind into medical / care at the anchor, so it grows with those functions."""
    if inkind_id() != "GRW":
        return anchor
    if os.getenv("SPE_SS_BRIDGE") == "BUDGET_LEVEL":
        raise ValueError("GRW is not defined on the budget-level bridge")
    d = anchor.copy()
    residual = float(d.loc["SOCIAL_SECURITY", "other_benefits"]) * (1.0 - _cash_part())
    for item, scheme in (("medical", "MED"), ("care", "LTC")):
        delta = float(table.loc[scheme, "inkind_market_share"]) * residual
        for scope in ("SOCIAL_SECURITY", "GENERAL_GOVERNMENT"):
            d.loc[scope, item] += delta
            d.loc[scope, "other_benefits"] -= delta
    return d


def cash_part_of_other():
    """Share of cash in the funds' 'other benefits' item at FY2024.

    Source: chatgpt-sq-fiscal-completion-20261126/Source_Bridge.csv (SHA-256 7e43e41d...), year 2024, SOCIAL_SECURITY:
    ss_cash 62.1978, ss_kind 51.6146; pension 57.8528 (ILO FY2024); medical / care = ss_kind x 44.6 / 80.4, x 14.3 / 80.4.
    The run-time tree does not materialise that file, so the four source figures are held here and re-checked after the run.
    """
    return 1.0 if inkind_id() == "GRW" else _cash_part()


def _cash_part():
    cash, kind, pension = 62.1978, 51.6146, 57.8528
    medical, care = kind * 44.6 / 80.4, kind * 14.3 / 80.4
    return (cash - pension) / (cash + kind - pension - medical - care)


def composition(rules_ss, table, kappa):
    """Cash / market / operations of the funds from their own fiscal items (year's values)."""
    r = rules_ss
    other_cash = kappa * r["other_benefits"]
    residual = r["other_benefits"] - other_cash
    cash = r["pension"] + other_cash
    market = r["medical"] + r["care"] + residual
    operations = (r["payroll"] + r["supplies"] + r["depreciation"] + r["net_fixed_capital"] + r["other_expense"]
                  + max(r["other_nonfinancial"], 0.0))
    total = cash + market + operations
    if residual_oth():
        med, ltc, oth = r["medical"], r["care"], residual
    else:
        a, b = float(table.loc["MED", "inkind_market_share"]), float(table.loc["LTC", "inkind_market_share"])
        med, ltc, oth = r["medical"] + a * residual, r["care"] + b * residual, 0.0
    items = dict(cash=dict(PEN=r["pension"] / cash, OTH=other_cash / cash),
                 market={k: v / market for k, v in dict(MED=med, LTC=ltc, OTH=oth).items() if v})
    return dict(cash_share=cash / total, mk_share=market / (market + operations), transfer_out=r["transfer_out"],
                total=total, residual_inkind=residual, items=items)
