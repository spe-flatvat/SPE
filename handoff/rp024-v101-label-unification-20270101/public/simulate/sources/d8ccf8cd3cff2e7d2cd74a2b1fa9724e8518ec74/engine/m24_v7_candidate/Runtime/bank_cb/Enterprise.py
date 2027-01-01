"""Bridge profit formation to native settlement and the fiscal fixed point."""
from collections import defaultdict
import csv
import os
from functools import lru_cache

import NativeClearing
from profit_bridge import initial_state, step

SECTORS = ("NFC", "FIN")
TAX_RATES = {"TAX": .218, "JOINT": .218, "WIDE": .292}
MODES = {"CONTROL", "PROFIT", "DIV", *TAX_RATES}
KEY = "profit_linked_dividend"


@lru_cache(maxsize=1)
def shares():
    with open(os.environ["SPE_PROFIT_SNA"], newline="") as handle:
        stats = {(r["sector"], r["item"]): float(r["value_trn"]) for r in csv.DictReader(handle)}
    return {s: (stats[s, "div"] + stats[s, "withdraw"]) / stats[s, "prop_paid"] for s in SECTORS}


def _property(label):
    return label.startswith(("property_income_", "direct_deposit_interest", "direct_loan_interest",
                             "gg_interest_direct_holder", "gg_interest_paid"))


# Research only (default OFF) SPE_RESEARCH_DIV_RULE=CCB | CCB2 | NOARREAR: conditional restraint of FIN dividend declarations.
# NOARREAR: no new declaration while an earlier declared dividend is still unpaid at the opening of the year.
# The retention share of a year is fixed before the year is solved, from the previous accepted year (RETAIN is set by AgentYear).
RETAIN = {}
RULE_LOG = {}
# Basel III capital conservation: buffer = 2.5/4.5 of the minimum, restricted by quartile of the buffer (100/80/60/40 %).
BUFFER = {"CCB": 2.5 / 4.5, "CCB2": 1.0}
TIERS = ((.25, 1.0), (.50, .8), (.75, .6), (1.0, .4))


def rule_share(year, prior, k_min):
    mode = os.environ["SPE_RESEARCH_DIV_RULE"]
    if mode == "CAPACITY":
        cap = 0.0
        if prior is not None and prior["year"] == year - 1:
            # Provision already entered accepted equity. Legacy payables use cash
            # first, without charging equity a second time.
            cap = max(0., min(prior["earnings"],
                              prior["equity"] - k_min * prior["assets"],
                              min(prior["cash"], prior["liquidity"]) - prior["payable"]))
        RETAIN[year] = 0.
        RULE_LOG[year] = dict(year=year, rule=mode, declaration_cap=cap, retained=0.)
        return 0.
    if mode == "NOARREAR":
        payable = 0.0 if prior is None or prior["year"] != year - 1 else prior["payable"]
        share = 1.0 if payable > 1e-8 else 0.0
        RETAIN[year] = share
        RULE_LOG[year] = dict(year=year, rule=mode, prior_unpaid_dividends=payable, retention_share=share, retained=0.0)
        return share
    if mode not in BUFFER:
        raise ValueError("SPE_RESEARCH_DIV_RULE must be CCB, CCB2 or NOARREAR")
    buffer = BUFFER[mode] * k_min
    if prior is None or prior["year"] != year - 1:
        share, adjusted = 0.0, None
    else:
        adjusted = (prior["equity"] - max(0.0, prior["provision"])) / prior["assets"]
        position = (adjusted - k_min) / buffer
        share = next((s for limit, s in TIERS if position < limit), 0.0)
    RETAIN[year] = share
    RULE_LOG[year] = dict(year=year, rule=mode, k_min=k_min, buffer=buffer, trigger_ratio=k_min + buffer,
                          prior_ratio=None if prior is None else prior["equity"] / prior["assets"],
                          prior_provision=None if prior is None else prior["provision"],
                          adjusted_ratio=adjusted, retention_share=share, retained=0.0)
    return share


def accrue(year, claims, basis, mode, noncash, nfc_cap=None, nfc_plan=None, passed=None):
    """Use actual native claims and preserve the original envelope and counterparties."""
    div_mode = mode in ("DIV", "JOINT", "WIDE") and year > 2026
    allocated = {}
    prepared = []
    diagnostic_base = 0.
    fin_retained = 0.
    for sector in SECTORS:
        operating, cfc, capex = basis[sector]
        income = defaultdict(float)
        for payer, payee, label, amount in claims:
            if _property(label) and (payer == sector or payee == sector):
                direction = "in" if payee == sector else "out"
                income[direction] += amount
                if label in noncash:
                    income["noncash_" + direction] += amount
            if payer == sector and payee == "CLR" and label == "property_income_paid":
                income["dividend_pool"] += amount
            if payer == sector and label == "corporate_tax":
                income["tax"] += amount
            if label.startswith("other_current_transfers"):
                income["transfer"] += amount * ((payee == sector) - (payer == sector))
        div = income["dividend_pool"] * shares()[sector]
        x = dict(os_net=operating, prop_rec=income["in"], prop_paid_nondiv=income["out"] - div,
                 div_existing=div, tax_existing=income["tax"], transfers_net=income["transfer"],
                 cfc_cash=cfc, capex=capex, noncash_in=income["noncash_in"],
                 noncash_out=income["noncash_out"])
        # Native settlement, rather than the pure function's standalone cash simulation,
        # owns payments, arrears and balances.
        profile, _ = step(x, {"dist_mode": "profit_linked" if div_mode else "existing"}, initial_state())
        diagnostic_base += profile["entrepreneurial_profit"]
        if div_mode and sector == "NFC" and nfc_cap is not None:   # M24x (default OFF): cash condition on the declaration
            cut = max(0., profile["dividends_declared"] - max(0., nfc_cap))
            profile = dict(profile, dividends_declared=profile["dividends_declared"] - cut,
                           retention_accrual=profile["retention_accrual"] + cut)
        if div_mode and sector == "NFC" and nfc_plan is not None:   # C1 (default OFF): smoothed declaration
            change = max(0., nfc_plan) - profile["dividends_declared"]
            profile = dict(profile, dividends_declared=profile["dividends_declared"] + change,
                           retention_accrual=profile["retention_accrual"] - change)
        if div_mode and sector == "FIN" and (os.getenv("SPE_RESEARCH_FIN_RETAIN") or os.getenv("SPE_RESEARCH_DIV_RULE")):
            if os.getenv("SPE_RESEARCH_DIV_RULE"):
                share = RETAIN.get(year, 0.0)
            else:
                share = float(os.environ["SPE_RESEARCH_FIN_RETAIN"])
                if not 0.0 < share <= 1.0:
                    raise ValueError("Research retention share must be in (0, 1]")
            if os.getenv("SPE_RESEARCH_DIV_RULE") == "CAPACITY":
                fin_retained = max(0., profile["dividends_declared"] - RULE_LOG[year]["declaration_cap"])
            else:
                fin_retained = share * profile["dividends_declared"]
            if year in RULE_LOG:
                RULE_LOG[year]["retained"] = fin_retained
            profile = dict(profile, dividends_declared=profile["dividends_declared"] - fin_retained,
                           retention_accrual=profile["retention_accrual"] + fin_retained)
        allocated[sector] = (income["dividend_pool"], div, profile["dividends_declared"])
        prepared.append((sector, x, profile))
    if not div_mode:
        return claims, prepared, max(0., diagnostic_base) * TAX_RATES.get(mode, 0.)
    revised = []
    for payer, payee, label, amount in claims:
        if payer in allocated and payee == "CLR" and label == "property_income_paid":
            pool, modeled, declared = allocated[payer]
            if pool:
                primary = amount * modeled / pool
                dividend = amount * declared / pool
                revised.extend([(payer, payee, label, amount - primary), (payer, payee, KEY, dividend)])
                continue
        revised.append((payer, payee, label, amount))
    # Common-settlement series: with SPE_DIV_SYMMETRIC=ON the same pass-through also applies without the C1 smoothed plan,
    # so the existing declaration rule's own changes reach the recipients in both directions.
    if nfc_plan is not None or os.getenv("SPE_DIV_SYMMETRIC", ""):
        # A declaration above the amount the clearing envelope was built on is new cash from NFC: it goes to the
        # recipients of the clearing property income, pro rata (a lower one is handled by the existing final pass).
        pool, modeled, declared = allocated["NFC"]
        excess = sum(a for p, q, l, a in claims if p == "NFC" and q == "CLR" and l == "property_income_paid")
        excess = excess * (declared - modeled) / pool if pool else 0.
        if os.getenv("SPE_RESEARCH_FIN_RETAIN") or os.getenv("SPE_RESEARCH_DIV_RULE"):
            if os.getenv("SPE_DIV_SYMMETRIC") != "ON":
                raise ValueError("Research retention requires symmetric recipient attribution")
            excess -= fin_retained
        targets = [i for i, (p, q, l, a) in enumerate(revised) if p == "CLR" and q in NativeClearing.DOMESTIC
                   and "transfer" not in l and l not in noncash]
        base = sum(revised[i][3] for i in targets)
        # D series (default OFF) SPE_DIV_SYMMETRIC=ON: a declaration below the envelope reduces the same recipients, pro rata,
        # by the same rule as one above it (otherwise the cut is first absorbed by the unallocated clearing surplus).
        symmetric = os.getenv("SPE_DIV_SYMMETRIC", "")
        if symmetric not in ("", "ON"):
            raise ValueError("SPE_DIV_SYMMETRIC must be ON or unset")
        if symmetric and excess < -1e-12 and base + excess < -1e-9:
            raise ValueError(("dividend cut above the recipients' claims", year, excess, base))
        if excess > 1e-12 or (symmetric and excess < -1e-12):
            if base <= 0.:
                raise ValueError(("no recipient for the dividend above the envelope", year))
            for i in targets:
                p, q, l, a = revised[i]
                revised[i] = (p, q, l, a + excess * a / base)
        if passed is not None:
            passed["excess"] = excess if symmetric else max(0., excess)
    return [r for r in revised if r[-1] > 0.], prepared, max(0., diagnostic_base) * TAX_RATES.get(mode, 0.)


def close(year, prepared, result, opening, closing):
    """Read settled cash and unpaid balances after the native clearing pass."""
    rows = []
    excluded = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")
    for sector, x, p in prepared:
        tax_paid = div_paid = prop_received = prop_paid = 0.
        paid_old = tax_old = div_old = 0.
        for _, payer, payee, label, _, paid in result["ledger"]:
            if payer == sector:
                tax_paid += paid * (label == "corporate_tax")
                div_paid += paid * (label == KEY)
                prop_paid += paid * (_property(label) or label == KEY)
            if payee == sector and _property(label):
                prop_received += paid
        for _, payer, payee, label, _, paid in result["repayments"]:
            if payer == sector:
                tax_old += paid * (label == "corporate_tax")
                div_old += paid * (label == KEY)
            if not label.startswith(excluded):
                paid_old += paid * ((payee == sector) - (payer == sector))
        tax_balance = sum(r["out"] for r in closing["arrears"] if r["payer"] == sector and r["item"] == "corporate_tax")
        div_balance = sum(r["out"] for r in closing["arrears"] if r["payer"] == sector and r["item"] == KEY)
        rows.append((year, sector, x["os_net"], x["cfc_cash"], x["os_net"] + x["cfc_cash"], x["prop_rec"],
                     x["prop_paid_nondiv"], p["entrepreneurial_profit"], x["tax_existing"], tax_paid,
                     x["tax_existing"] - tax_paid, tax_old, tax_balance, p["dividends_existing"],
                     p["dividends_declared"], div_paid, div_old, div_balance, p["retention_accrual"],
                     x["noncash_in"], x["noncash_out"], prop_received, prop_paid, paid_old,
                     opening["dep"].get(sector, 0.), closing["dep"].get(sector, 0.), x["capex"]))
    return rows


SCHEMA = ("year sector os_net cfc os_gross property_receivable property_payable_nondiv "
          "entrepreneurial_profit tax_accrued tax_current_paid tax_current_unsettled tax_old_paid tax_close "
          "dividend_proxy dividend_declared explicit_dividend_paid explicit_dividend_old_paid explicit_dividend_close "
          "retention_accrual noncash_in noncash_out property_cash_received property_cash_paid "
          "old_net_cash deposits_open deposits_close capex")
