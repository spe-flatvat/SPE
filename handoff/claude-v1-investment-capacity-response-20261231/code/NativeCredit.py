"""Scoped FIN bridge. Reserves and equity are diagnostic state, not ledger money."""
import math
import os

import pandas as pd

from Enterprise import SCHEMA
from fin_credit import P0, Session, initial_state, step

MODES = ("FUND", "STANDARD", "CAPITAL", "LIQUIDITY")
BORROWERS = ("HH", "NFC")
CONTROL_COUNT = 7


def cash_earnings(line):
    """Screening reference of the borrower limit: entrepreneurial profit - accrued tax + consumption of fixed capital, floored at 0."""
    return max(0., line["entrepreneurial_profit"] - line["tax_accrued"] + line["cfc"])


def prior_base_on():
    """M24at switch. Unset: the screening reference is the current year's trial value (M24ar). PRIOR: the previous accepted year's."""
    mode = os.getenv("SPE_CREDIT_BASE", "")
    if mode not in ("", "PRIOR"):
        raise ValueError(mode)
    return mode == "PRIOR"


def setup(agent, mode):
    if mode not in MODES:
        raise ValueError(mode)
    table = pd.read_csv(os.environ["SPE_FIN_BOJ"])
    def item(sector, code):
        rows = table[table.subsector.str.startswith(sector) & table["item"].str.startswith(code)]
        return float(rows.iloc[0].value_trn)
    ledger = agent.led
    deposits = ledger.L["FIN"]["DEP"]
    reserves = item("BOJ", "Ab/L") * deposits / item("BANK", "A/L")
    equity_ratio = item("FIN_ALL", "Ea/L") / item("FIN_ALL", "Z/A")
    liquidity_ratio = reserves / deposits
    params = dict(leak=P0["leak"], k_min=equity_ratio * (1 if mode == "CAPITAL" else .5),
                  liq_min=liquidity_ratio * (1 if mode == "LIQUIDITY" or os.getenv("SPE_LIQ_STRESS") == "ON" else .5),
                  existing_credit_frame_on=mode == "FUND", rate_hh=0., rate_nfc=0., rate_dep=0.)
    diagnostic = os.getenv("SPE_RESEARCH_CAPITAL_RATIO", "")
    if diagnostic:
        ratio = float(diagnostic)
        if not 0.0 < ratio < params["k_min"]:
            raise ValueError("Research capital ratio must be positive and below the fixed ratio")
        params["k_min"] = ratio
    import NativePayPolicy   # M24x (default OFF)
    NativePayPolicy.bank_params(params)
    loans = ledger.A["FIN"]["LOAN"]
    bonds = ledger.A["FIN"]["BOND"]
    hh = ledger.L["HH"]["LOAN"]
    # Unallocated legacy loans enter the capital denominator separately.
    nfc = ledger.L["NFC"]["LOAN"]
    equity = equity_ratio * (loans + bonds + reserves)
    session = Session(params, initial_state(equity, reserves, deposits, hh, nfc, bonds))
    session.s["other_loans"] = loans - hh - nfc
    session.fin_other_open = ledger.A["FIN"]["OTHER"]   # M24y: baseline for bonds bought from the pension reserve
    if prior_base_on():   # M24at: first year's reference comes from the fixed base-year (2026) enterprise ledger; no fill-in
        rows = [dict(zip(SCHEMA.split(), line)) for line in agent.cash_result["enterprise_profit"]]
        rows = [r for r in rows if r["year"] == 2026 and r["sector"] == "NFC"]
        if len(rows) != 1:
            raise ValueError("SPE_CREDIT_BASE=PRIOR needs exactly one 2026 NFC enterprise-profit line, got %d" % len(rows))
        session.s["screen_base_prior"] = cash_earnings(rows[0])
    return session


def before(session):
    s = session.s
    dividend_guess = next(reversed(session.hist.values()))["dividend_limit"] if session.hist else 0.
    return [0., 0., 0., 0., s["inc_hh"], s["inc_nfc"], dividend_guess]


def values(controls):
    return dict(zip(("credit_approve_hh", "credit_approve_nfc", "credit_repay_hh",
                     "credit_repay_nfc", "credit_inc_hh", "credit_inc_nfc", "credit_dividend_limit"), controls))


def evaluate(session, trial, year):
    """Screen desired orders, then trial only credit actually drawn for delivery."""
    row, ledger = trial.rows[-1], trial.led
    base = session.s
    profits = {line[1]: dict(zip(SCHEMA.split(),line))
               for line in trial.cash_result["enterprise_profit"]}
    fin = profits["FIN"]
    nfc = profits["NFC"]
    cash = next(line for line in trial.cash_result["accounting_journal"] if line[1] == "FIN")
    cash_net = cash[4] + cash[5]
    dividend_cash = fin["explicit_dividend_paid"] + fin["explicit_dividend_old_paid"]
    other = sum(ledger.L[k]["LOAN"] for k in ledger.L if k not in BORROWERS)
    # Current balances strip the current incremental transactions, preserving
    # legacy credit and repayment once. The trial itself adds those flows.
    legacy_delta = {}
    for sector in BORROWERS:
        name = sector.lower()
        legacy_delta[name] = (ledger.L[sector]["LOAN"] - base["loans_"+name]
                              - row["credit_draw_"+name] + row["credit_paid_"+name])
    draws = sum(row["credit_draw_"+k.lower()] for k in BORROWERS)
    paid = sum(row["credit_paid_"+k.lower()] for k in BORROWERS)
    x = dict(d_loans_hh_exist=legacy_delta["hh"], d_loans_nfc_exist=legacy_delta["nfc"],
             d_bonds_exist=ledger.A["FIN"]["BOND"]-base["bonds"],
             d_deposits_exist=ledger.L["FIN"]["DEP"]-base["deposits"]-draws+paid,
             other_loans=other, cash_net_fin=cash_net,
             retention_fin=fin["retention_accrual"], div_declared_fin=fin["dividend_declared"],
             demand_hh=row["credit_request_hh"], demand_nfc=row["credit_request_nfc"],
             hh_income=max(0., row["HH_disposable"]),
             nfc_base=cash_earnings(nfc),
             settled_dividends=dividend_cash,
             hh_funds=row["credit_funds_hh"], nfc_funds=row["credit_funds_nfc"])
    if prior_base_on():   # M24at: screen against the previous accepted year; keep this year's value for the next one
        x["nfc_base_current"] = x["nfc_base"]
        x["nfc_base"] = base["screen_base_prior"]
    mode = os.getenv("SPE_REPAYMENT", "")
    if mode not in ("", "R1", "R2"):
        raise ValueError(mode)
    if mode:
        x["cohort_year"] = year
    if mode == "R2":
        for sector in BORROWERS:
            label = sector.lower()
            account = ledger.sector_acct[(year,sector)]
            # Reconstruct payables-era cash before the trial principal transfer.
            # Remove all gross same-year draws, including the legacy draw.
            funding = trial.cash_result.get("row_funding", {})
            excluded_close = funding.get("nfc_cash_credit" if label == "nfc" else "refund", 0.)
            x[label+"_funds"] = max(0., ledger.A[sector]["DEP"] + row["credit_paid_"+label]
                                     - account.get("fin:loan_draw",0.) - excluded_close)
    if os.getenv("SPE_CONTRACT_PRIORITY") == "A":
        from fin_credit import P0
        if mode != "R2" or {**P0, **session.p}["maturity"] != 5:
            raise ValueError("Candidate A requires the fixed five-year R2 cohorts")
        from ContractPriority import reserve
        account = ledger.sector_acct[(year, "NFC")]
        cohort = base.get("cohorts_nfc", {}).get("cohorts", [])
        priority = reserve(year=year, cohorts=[(c["year"],c["principal"],c["paid"]) for c in cohort],
            term=5, pre_principal=ledger.A["NFC"]["DEP"] + row["credit_paid_nfc"]
            - account.get("fin:loan_draw",0.) - trial.cash_result.get("row_funding", {}).get("nfc_cash_credit",0.),
            ledger=trial.cash_result["ledger"],
            planned=row["CFP_maintenance_demand"]+row["CFP_expansion_demand"])
        x["nfc_funds"] = priority["pre_investment_own_cash"]
        for key,value in priority.items():
            row["A_"+key] = value
    # M24an (default OFF): principal is limited to the cash-ledger amount, i.e. the funds the NFC has before clearing
    # plus the principal already deducted in this trial.  The rest stays a bank claim in arrears.
    principal_basis = os.getenv("SPE_NFC_PRINCIPAL", "")
    if principal_basis not in ("", "OPENING_CASH"):
        raise ValueError("SPE_NFC_PRINCIPAL must be OPENING_CASH or unset")
    if principal_basis:
        if mode != "R2":
            raise ValueError("SPE_NFC_PRINCIPAL requires the R2 repayment route")
        x["nfc_funds"] = min(x["nfc_funds"], max(0., row["credit_paid_nfc"] + trial.cash_result["nfc_settlement_funding"]))
    # M24x (default OFF): principal ranks below the current claims.  Applied after every route that sets the
    # repayment funds (R2 and the contract-priority candidate A), otherwise the latter overwrites it.
    import NativePayPolicy
    if "PRINCIPAL_JUNIOR" in NativePayPolicy.orders():
        x["nfc_funds"] = max(0., x["nfc_funds"] - NativePayPolicy.unpaid_before_principal(trial.cash_result["ledger"]))
    # M24y (default OFF): bank capital on a closed basis, and partial approval above the borrower limit
    import NativeClosure
    if NativeClosure.on("SPE_BANK_CFC"):
        x["retention_fin"] -= fin["cfc"]
    mode = NativeClosure.recv_mode()
    if mode == "NOPAYER":
        x["retention_fin"] -= NativeClosure.no_payer_share(trial.cash_result["ledger"])
    if mode == "EXCLUDE":
        unpaid = math.fsum(a - p for _, payer, payee, _, a, p in trial.cash_result["ledger"] if payee == "FIN" and payer != "FIN")
        later = math.fsum(rows[-1] for _, payer, payee, _, *rows in trial.cash_result["repayments"] if payee == "FIN" and payer != "FIN")
        x["retention_fin"] -= unpaid - later
    if NativeClosure.on("SPE_BANK_BOOK"):
        from fin_sector import get
        book = trial.fin_sector_book
        insurer = get(book,"INS_PENSION","BOND","A")
        if os.getenv("SPE_INS_PENSION") and getattr(trial,"gov_plan",None) is not None:
            from NativePension import BASE_BOND   # later insurer purchases are already outside the bank's bonds
            insurer = BASE_BOND
        x["book_adjust"] = -get(book,"BOJ","BOND","A") - insurer + ledger.A["FIN"]["OTHER"] - session.fin_other_open
    funding = trial.cash_result.get("row_funding", {})
    if "fin_coupon" in funding:   # M24ad: bank-held ROW securities earn income and use capital
        x["retention_fin"] += funding["fin_coupon"]
        x["book_adjust"] = x.get("book_adjust", 0.) + funding["fin_bond_face"]
    if funding.get("fx_face"):   # research: open FX position needs FX_CHARGE of capital, not only k_min
        import Research_Recovery as RR
        k_min = session.p.get("k_min", .0371)
        x["book_adjust"] = x.get("book_adjust", 0.) + funding["fx_face"] * max(0., RR.FX_CHARGE / k_min - 1.)
    if NativeClosure.on("SPE_BANK_PARTIAL"):
        x["partial_cap"] = max(0., row["CFP_maintenance_demand"])
    allocation=trial.cash_result.get("sector_coupon")
    if allocation:
        # No second cash payment: restrict the identified subsidiaries' actual
        # proceeds within the consolidated FIN clearing result.
        x["cash_net_fin"]-=sum(paid for accrued,paid in allocation.values())
        x["retention_fin"]-=sum(accrued for accrued,paid in allocation.values())
    cb_plan=trial.cash_result.get("cb_plan")
    if cb_plan:
        released=cb_plan[1]["interest_setoff"]
        # Earmarked receipts were excluded above. Set-off frees previously
        # restricted cash in the diagnostic bank capacity; no reserve is issued.
        x["cash_net_fin"]+=released
        x["retention_fin"]+=released
    ext = trial.cash_result.get("external_positions")
    if ext is not None:
        # Own claim recovery retires a deposit liability; it is not reserve funding.
        x["cash_net_fin"] -= ext["bank_recovered"]
        x["other_loans"] += ext["bank_close"]
        x["foreign_bank_stock"] = ext["bank_close"]
    import NativeBankLiquidity   # post-M24 C2 (default OFF)
    if NativeBankLiquidity.hqla_on() or NativeBankLiquidity.irr_duration() is not None:
        from fin_sector import get
        import Research_Closure as RC
        if not NativeClosure.on("SPE_BANK_BOOK") or os.getenv("SPE_CB_PURCHASE") or (os.getenv("SPE_CB_FACILITY") and NativeBankLiquidity.hqla_on() and not RC.HQLA):
            raise ValueError("the bond liquidity basis needs the bank-only book and no central bank operation")
        x["bank_bonds_open"] = max(0., get(trial.fin_sector_book, "BANK", "BOND", "A"))
        if RC.HQLA:   # face pledged for the loan outstanding at the opening is not liquid
            from NativeCBOps import HAIRCUT_RATIO
            x["research_pledged_open"] = min(x["bank_bonds_open"], max(0., session.s.get("cb_loan", 0.)) / HAIRCUT_RATIO)
            x["bank_bonds_open"] -= x["research_pledged_open"]
    choice_mode = os.getenv("SPE_CREDIT_CHOICE", "")
    choice = {}
    if choice_mode:
        from NativeAsset import SALE_SHARE
        from NativeExternal import envelope
        sale = trial.cash_result["bond_sale"]
        govt_purchase = max(0., float(trial.F["CENTRAL"].loc[year,"net_issuance"]))
        market = getattr(trial,"gov_plan",None)
        if market is not None:
            if os.getenv("SPE_INS_PENSION"):
                from NativePension import BASE_BOND
                from fin_sector import get
                insured_open = get(trial.fin_sector_book,"INS_PENSION","BOND","A")-BASE_BOND
                x["d_bonds_exist"]-=insured_open+market["ins_actual"]
            govt_purchase=market["fin_actual"]
            x["gov_purchase_encumbrance"]=session.p["leak"]*govt_purchase
        choice = dict(choice_mode=choice_mode, external_actual=ext["bank_acquired"],
                      external_demand=min(ext["due_eligible"], envelope(row["gdp_nominal"])),
                      sold_actual=sale["sold"], hh_headroom=max(0.,sale["hh_available"]-sale["hh_floor"]),
                      sale_limit=(sale["fin_bonds_before"] if choice_mode=="C4" else base["bonds"] * SALE_SHARE),
                      government_purchase=govt_purchase, bond_coupon=__import__("Research_Closure").effective_rate(.00698, year),
                      nfc_arrears_open=float(session.s.get("arrears_nfc", 0.)),
                      nfc_incremental_open=float(session.s.get("inc_nfc", 0.)))
        if market is not None:
            choice["government_voluntary"]=max(0.,market["offer"]-trial.cash_result["government_market"]["hh_wish"]-trial.cash_result["government_market"]["nfc_wish"])
    import expbank
    cr_on, cr_price, cr_hurdle = expbank.cr_flags()
    cr_info = {}
    if cr_on:
        assert choice, "credit-risk candidate needs the credit choice"
        est = expbank.cr_estimate(year)
        quote = expbank.cr_quote(est, cr_price)
        choice["cr"] = dict(est, quote=quote)
        cr_info = dict(cr_quote=quote, cr_el=est["el_annual"], cr_pcum=est["p_cum"], cr_loss_given=est["loss_given"],
                       cr_status=est["status"], cr_demand_plan=x["demand_nfc"], cr_hurdle_rho="", cr_hurdle_declined=0)
        if cr_hurdle:
            rho = expbank.opening_return(year)
            cr_info["cr_hurdle_rho"] = rho
            if rho is not None and not expbank.firm_accepts(quote, rho):   # no accepted year yet: no basis, no decline
                x["demand_nfc"] = 0.
                cr_info["cr_hurdle_declined"] = 1
        expbank.NOW = quote
    bank_mode = os.getenv("SPE_BANK_STRUCT", "")
    if bank_mode:
        assert choice and bank_mode in ("L1", "L2A", "L2B", "L3")
        choice.update(bank_mode=bank_mode, signed_operating_cash=row["D_nfc_operating_cash_raw"])
        # SPE_SCREEN_CASH=PRIOR (default unset): repayment capacity is screened on the previous accepted year's operating
        # cash, not on the current trial value, which itself depends on whether the loan is approved.
        screen_mode = os.getenv("SPE_SCREEN_CASH", "")
        if screen_mode not in ("", "PRIOR"):
            raise ValueError("SPE_SCREEN_CASH must be PRIOR or unset")
        if screen_mode == "PRIOR":
            prior_cash = row.get("CFP_expected_operating_cash_lagged")
            if prior_cash is not None and math.isfinite(float(prior_cash)):
                choice["screen_cash"] = float(prior_cash)
            elif year > 2027:   # 2027 has no accepted operating-cash line yet; it keeps the current value
                raise ValueError(("SPE_SCREEN_CASH=PRIOR needs the previous year's operating cash", year))
    if os.getenv("SPE_CROSS_LOSS") == "D2":
        from NativeLoss import finance_provision
        x["loss_other_target"] = finance_provision(trial.cash_state)
    liquidity_mode = os.getenv("SPE_BANK_CB", "")
    reserve_scope = os.getenv("SPE_RESERVE_SCOPE", "")
    if reserve_scope not in ("", "ONUS") or (reserve_scope and not liquidity_mode):
        raise ValueError(("Unsupported SPE_RESERVE_SCOPE", reserve_scope))
    custody = os.getenv("SPE_CUSTODY_SCOPE", "")
    if custody not in ("", "LIABILITY") or (custody and not reserve_scope):
        raise ValueError(("Unsupported SPE_CUSTODY_SCOPE", custody))
    if liquidity_mode:
        from NativeBankIncome import MODE as income_mode, ITEMS, signed_cash
        from NativeLiquidity import cash_components, facility
        flows = cash_components(trial.cash_result, ext["bank_recovered"] if ext else 0.,
                                allocation or {}, cb_plan[1]["interest_setoff"] if cb_plan else 0.)
        from math import fsum
        if income_mode:
            # Domestic on-us interest settles in deposit liabilities. Keep the
            # accepted FCE cash and profit; remove it only from the reserve proxy.
            direct_cash = sum(signed_cash(trial.cash_result[key]) for key in ("ledger", "repayments"))
            x["cash_net_fin"] -= direct_cash
            flows = {key: value for key, value in flows.items() if key[2] not in ITEMS}
        if abs(fsum(flows.values()) - x["cash_net_fin"]) > 1e-8:
            raise ValueError(("Unidentified difference in reserve proxy bridge", year))
        if reserve_scope:
            # M24n diagnostic switch (default OFF): payments between FIN and a model
            # depositor move deposit liabilities only, never the reserve proxy.
            from NativeLiquidity import on_us_scope
            flows, x["cash_net_fin"] = on_us_scope(flows, custody == "LIABILITY")
            x["onus"] = True
        x["bank_cb_mode"] = liquidity_mode
        # National facility terms are documented. The simulated aggregate has no award,
        # bank-specific eligibility or pledged-lot inventory.
        contract = facility(max(0.,-(base["reserves"] + x["cash_net_fin"]
                            - session.p["liq_min"]*base["deposits"])), None) if liquidity_mode == "M2" else None
        x["facility_draw"] = 0. if contract is None else contract["approved"]
        if x["facility_draw"]:
            raise ValueError("No verified native institution counterparty")
    operations, cb = (), {}
    if os.getenv("SPE_CB_FACILITY", "") or os.getenv("SPE_CB_PURCHASE", ""):
        import NativeCBOps
        assert choice and liquidity_mode and "government_voluntary" in choice
        probe, _ = step(dict(x, **choice), session.p, base)
        disposals = 0.
        if os.getenv("SPE_CB_COLLATERAL") == "RETAINED":
            from NativeDebtRoll import SHARE, enabled
            if enabled():
                # Exclude all FIN maturities conservatively because the roll is consolidated.
                disposals += SHARE * trial.led._open[("FIN", "BOND")][0]
            disposals += choice["sold_actual"]
            disposals += (getattr(trial, "f_repay_paid", {}) or {}).get("FIN", 0.)
            disposals += (getattr(trial, "surplus_paid", {}) or {}).get("FIN", 0.)
        operations, cb = NativeCBOps.plan(x, choice, session.p, base, probe, trial.fin_sector_book, disposals)
        x["cash_net_fin"] += sum(value for _, value in operations)
        x["retention_fin"] -= cb["cb_interest"]
    import NativePayPolicy   # M24x (default OFF): no new NFC credit to a borrower in arrears
    if NativePayPolicy.arrears_stop(base.get("arrears_nfc", 0.)):
        x["demand_nfc"] = 0.
    screen, _ = step(dict(x, **choice), session.p, base)
    if choice:
        trial.cash_result["credit_choice"] = screen["choice"]
    execution = dict(x, demand_hh=row["credit_draw_hh"], demand_nfc=row["credit_draw_nfc"])
    outcome = session.trial(year, execution)
    result = dict(year=year, **outcome)
    result.update(demand_hh=x["demand_hh"], demand_nfc=x["demand_nfc"],
                  approved_hh=screen["approved_hh"], approved_nfc=screen["approved_nfc"],
                  approved_total=screen["approved_total"], rejected=screen["rejected"],
                  binding=screen["binding"], executed_hh=outcome["approved_hh"],
                  executed_nfc=outcome["approved_nfc"], executed_total=outcome["approved_total"],
                  cash_net_before_reserve_memo=cash_net,
                  loans_open_hh=base["loans_hh"], loans_open_nfc=base["loans_nfc"],
                  deposits_open=base["deposits"], bonds_open=base["bonds"],
                  equity_open=base["equity"], reserves_open_proxy=base["reserves"],
                  legacy_loan_net_hh=x["d_loans_hh_exist"],
                  legacy_loan_net_nfc=x["d_loans_nfc_exist"],
                  legacy_deposit_net=x["d_deposits_exist"], bond_net=x["d_bonds_exist"],
                  opening_due_hh=base["arrears_hh"], opening_due_nfc=base["arrears_nfc"] - outcome.get("refi_nfc", 0.),
                  repayment_funds_hh=x["hh_funds"], repayment_funds_nfc=x["nfc_funds"],
                  screening_base_nfc=x["nfc_base"], screening_base_hh=x["hh_income"],
                  legacy_open_nfc=base["loans_nfc"]-base["inc_nfc"],
                  legacy_open_hh=base["loans_hh"]-base["inc_hh"])
    result.update(cr_info)
    if "nfc_base_current" in x:
        result.update(screening_base_nfc_current_year=x["nfc_base_current"], screening_reference="PRIOR_YEAR")
    if cb:
        result.update(cb)
        session._t[2]["cb_loan"] = cb["cb_loan_close"]
    if bank_mode:
        result.update(screen["choice"]["meta"]["bank_screen"])
        result.update(bank_cash_flow=x["cash_net_fin"],
                      bank_reserve_close_residual=outcome["reserves_close"]-base["reserves"]
                          -x["cash_net_fin"]+outcome["reserve_leak_memo"])
    if liquidity_mode:
        from NativeLiquidity import trial_record
        result.update(facility_draw=x["facility_draw"], facility_collateral_locked=0.,
                      facility_borrowing=0., facility_principal_paid=0., facility_interest=0.,
                      dividend_current_paid=fin["explicit_dividend_paid"],
                      dividend_prior_paid=fin["explicit_dividend_old_paid"],
                      dividend_invoice_close=fin["explicit_dividend_close"],
                      consolidated_fin_bonds=ledger.A["FIN"]["BOND"],
                      fin_bond_excluded_pension=ledger.A["FIN"]["BOND"]-outcome["bonds_close"])
        trial_record(trial, result, flows, bool(reserve_scope), operations)
    dividend_limit = outcome["dividend_limit"]
    own_cash_mode = os.getenv("SPE_FIN_DIVIDEND_CASH", "")
    if own_cash_mode not in ("", "OWN"):
        raise ValueError("SPE_FIN_DIVIDEND_CASH must be OWN or unset")
    if own_cash_mode:   # M24aj (default OFF): existing rule fin_liq.pay_dividend - also limited by own settlement cash
        # Cash before this year's dividends and ROW bond purchase (the purchase is made from what is left).
        acquisition = trial.cash_result.get("row_funding", {}).get("fin_issue", 0.)
        own_cash = trial.cash_state["dep"]["FIN"] + dividend_cash + acquisition
        dividend_limit = min(dividend_limit, max(0., own_cash))
        result.update(fin_cash_before_dividend=own_cash, fin_dividend_rule_limit=outcome["dividend_limit"],
                      fin_dividend_cash_limit=dividend_limit,
                      fin_dividend_cash_binding=int(own_cash < outcome["dividend_limit"] - 1e-8))
    controls = [screen["approved_hh"], screen["approved_nfc"],
                outcome["principal_hh"], outcome["principal_nfc"],
                base["inc_hh"], base["inc_nfc"], dividend_limit]
    return result, controls
