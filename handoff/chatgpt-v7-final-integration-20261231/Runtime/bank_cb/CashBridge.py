"""Map a native accrual trial to the independent Claude cash ledger."""
from collections import defaultdict
from pathlib import Path
import os
import sys

import pandas as pd

ROOT = Path(os.environ["SPE_FCE_ROOT"])
sys.path.append(str(ROOT / "Code"))
from fce import FUN
from fce_api import settle_year
from inputs import unid_ident_factory

SHARES = pd.read_csv(ROOT / "Data/SS_Scheme_Allocation_Shares.csv", index_col=0)
import NativeSSBasis
SHARES = NativeSSBasis.shares(SHARES, ROOT)   # M24s: unchanged unless SPE_SS_SCHEME_COVERAGE=SS_FUNDS
OPTIONS = dict(row_fin=True, clr_memo=True, unid_memo=True, noncash=True,
               unid_ident=True, ss_scheme=True, repay=True, ss_reserve_draw=False)


def split(deposits):
    ss = deposits.pop("SS", 0.0)
    deposits.update({name: ss * SHARES.loc[key, "contrib_share"] for key, name in FUN.items()})
    return deposits


def pen_only_income_cut(claims, forgone, fund_forgone=None):
    """M24q: the SS investment income already excludes the sold PEN assets.  Split it by the existing capital shares here so
    that the whole reduction falls on PEN and the other schemes receive what they received before."""
    out, done = [], False
    for p, q, item, amount in claims:
        if q != "SS" or item != "gg_interest_received":
            out.append((p, q, item, amount))
            continue
        cut = dict(fund_forgone or {}, PEN=forgone)   # M24ap: each scheme bears only its own lost income
        full = amount + sum(cut.values())
        for key, name in FUN.items():
            value = full * SHARES.loc[key, "capital_share"] - cut.get(key, 0.)
            if value < -1e-12:
                raise ValueError("PEN investment income below the forgone amount")
            if value:
                out.append((p, name, item, value))
        done = True
    if not done:
        raise ValueError("SS investment income claim not found")
    return out


def cash_trial(ledger, opening, nominal, patient_claim=None, domestic_profit=None, os_total=0., enterprise_basis=None, enterprise_mode="", fin_dividend_limit=None, external_config=None, anchor_formation=None, pension_draw=0., pension_drawn=0., pension_forgone=0., ss_finance=None, fund_quote=None):
    year = ledger.year
    claims = [(p, q, item, value) for y, p, q, item, value in ledger.flows
              if y == year and p != q]
    net = defaultdict(float)
    for payer, payee, _, amount in claims:
        net[payer] -= amount
        net[payee] += amount
    raw_financing = {s: ledger.A[s]["DEP"] - ledger._open[(s, "DEP")][0] - net[s]
                     for s in ledger.A if s != "FIN"}
    if pension_draw:
        raw_financing["SS"] -= pension_draw      # the PEN reserve is never shared with other schemes
    fund_draw = fund_quote["draw"] if fund_quote else {}
    if fund_draw:   # M24ap (default OFF): health / care reserves go to their own scheme only
        raw_financing["SS"] -= sum(fund_draw.values())
    financing = split(raw_financing)
    for key, q in fund_draw.items():
        financing["SS_" + key] += q
    if pension_draw:
        financing["SS_PEN"] += pension_draw
    if external_config is not None:
        financing["GOV"] += external_config.get("cb_receipt",0.)
    if opening is None:
        opening = dict(dep=split({s: ledger._open[(s, "DEP")][0] for s in ledger.A
                                  if s != "FIN"}), arrears=[], ext=0.0, reserve={})
    if anchor_formation is not None:
        scheduled, anchor_tx, anchor_trace = anchor_formation.prepare(claims)
    else:
        scheduled = claims
    closure = os.getenv("SPE_CLOSURE") == "ON"
    if closure:
        from Closure import carve_patient
        settlement_claims = carve_patient(scheduled, patient_claim)
    else:
        settlement_claims = scheduled
    external_mode = os.getenv("SPE_EXTERNAL", "")
    offset = 0.
    if external_mode == "FULL" and os.getenv("SPE_NATIVE_ROW","") and os.getenv("SPE_DISCONTINUITY") != "OFFSET":
        from ext_sector import authorized_setoff
        offset=authorized_setoff(0.,0.,True,False,False)
    elif external_mode == "FULL":
        from ExternalSettlement import setoff
        settlement_claims, offset = setoff(settlement_claims)
    primary = os.getenv("SPE_PRIMARY", "")
    if primary:
        from PrimaryIncome import REINVEST, allocation, equity_pair, split_property
        if primary not in ("CLASSIFY","FULL") or external_mode != "FULL":
            raise ValueError("Primary-income treatment needs the final external route")
        settlement_claims = split_property(settlement_claims, allocation(os.environ["SPE_PRIMARY_TABLE"]))
    asset_mode=os.getenv("SPE_ASSET", "")
    coupon_basis,asset_basis=[],[]
    sold_coupon=0.
    if asset_mode=="FULL":
        primary_nfc_stock=opening.get("native_bond_nfc_cum",0.)
        transferred=opening.get("native_bond_sale_cum",0.)+opening.get("native_bond_primary_cum",0.)
        if transferred:
            from NativeAsset import coupon
            settlement_claims,sold_coupon=coupon(settlement_claims,transferred,ledger._open[("GOV","BOND")][1])
        if primary_nfc_stock:
            # Use the same legacy proportional coupon attribution, reassigned to NFC.
            from NativeAsset import coupon
            settlement_claims, _ = coupon(settlement_claims,primary_nfc_stock,ledger._open[("GOV","BOND")][1],"NFC")
        from AssetIncome import asset_link, match_government_coupon
        settlement_claims,coupon_basis=match_government_coupon(
            settlement_claims,{s:max(0.,ledger._open[(s,"BOND")][0]-(transferred if s=="HH" else primary_nfc_stock)) for s in ("HH","NFC")},
            ledger._open[("GOV","BOND")][1])
        native_mode = os.getenv("SPE_CLAUDE_PROPERTY", "")
        if native_mode:
            from NativeProperty import form_claims
            settlement_claims, equity_income, asset_basis, holder_equity, income_state, holder_stock = form_claims(
                settlement_claims, opening, year, os_total, domestic_profit, native_mode)
            settlement_claims = settlement_claims + equity_income
        else:
            settlement_claims,asset_basis=asset_link(settlement_claims,opening,year,domestic_profit)
    if os.getenv("SPE_CLAUDE_PROPERTY") and asset_mode != "FULL":
        raise ValueError("Claude integration requires the full asset route")
    import NativeClearing   # M24aa (default OFF)
    clearing_records = [] if NativeClearing.basis() else None
    if NativeClearing.basis() and year > 2026:
        settlement_claims, clearing_records = NativeClearing.balance(year, settlement_claims)
    accounting = os.getenv("SPE_GOV_ACCOUNTING") == "ON"
    noncash = ("imputed_contribution_unclassified_payer",)
    if os.getenv("SPE_GOV_INCOME") in ("PAYROLL", "FULL"):
        noncash += ("government_imputed_compensation",)
    if primary == "FULL":
        noncash += (REINVEST,)
    if accounting and year == 2026:
        noncash += ("demand_remainder_unidentified",)
    ss_institution = os.getenv("SPE_SS_INSTITUTION") == "S1"
    if ss_institution:
        from SSInstitution import ITEM, trace as ss_trace
        noncash += (ITEM,)
    full_external = os.getenv("SPE_FINANCE") == "FULL"
    if full_external:
        from Finance import own_cash_settler
        settlement = own_cash_settler()
        options = dict(OPTIONS, row_fin=False)
    else:
        settlement, options = settle_year, OPTIONS
    if enterprise_mode:
        from Enterprise import accrue, close
        import NativePayPolicy   # M24x (default OFF)
        nfc_cap = opening.get("nfc_ocf_prior") if NativePayPolicy.dividend_rule() in ("OCF", "FREE") else None
        nfc_plan, div_passed = None, {}
        if NativePayPolicy.dividend_rule() == "LINTNER" and year > 2026:
            nfc_plan = opening["nfc_div_plan"]["div_declared"]
        settlement_claims, enterprise_accrual, enterprise_tax = accrue(
            year, settlement_claims, enterprise_basis, enterprise_mode, noncash, nfc_cap, nfc_plan, div_passed)
    if clearing_records is not None and year > 2026:   # M24ab (default OFF)
        settlement_claims, removed = NativeClearing.final(year, settlement_claims, noncash)
        clearing_records = clearing_records + removed
    if fin_dividend_limit is not None:
        from FINDividends import apply_limit, restore
        opening_for_settlement, claims_for_settlement, controls = apply_limit(
            opening, settlement_claims, year, fin_dividend_limit)
    else:
        opening_for_settlement, claims_for_settlement = opening, settlement_claims
    if os.getenv("SPE_NATIVE_ROW",""):
        options["row_assignments"]=opening.get("external_assignments",())
        if external_config is not None:
            external_config["already_routed_recovery"]=True
    funding_order = None
    if os.getenv("SPE_ROW_FUNDING"):
        from NativeROWFunding import prepare, service_legs, finish
        if not full_external or not os.getenv("SPE_NATIVE_ROW") or os.getenv("SPE_ROW_CASH_TRACE") != "1":
            raise ValueError("ROW funding requires the finite observed FCE route")
        funding_floor = 0. if external_config is None else external_config["floor"]
        import NativeROWFunding
        extra = {}
        if NativeROWFunding.ALLOC:   # M24ad (default OFF)
            extra = dict(nfc_floor=0. if external_config is None else external_config.get("nfc_floor", 0.),
                         legacy=NativeROWFunding.legacy_income(claims_for_settlement))
        opening_for_settlement, funding_order = prepare(
            year, opening, opening_for_settlement, financing, funding_floor, **extra)
        options["row_funding_service"] = service_legs(
            year, opening.get("row_funding_bonds", ()), funding_order.netting if funding_order else ())
    if os.getenv("SPE_ROW_CAPACITY"):
        options["rowcap_restricted"] = opening.get("rowcap_restricted",0.)
        if os.getenv("SPE_ROW_OWN"):   # M24ac (default OFF): prior-year own pass-through receipts become usable
            if os.getenv("SPE_ROW_OWN") != "LAG":
                raise ValueError("SPE_ROW_OWN must be LAG or unset")
            own_release = min(options["rowcap_restricted"], opening.get("row_own_pending", 0.))
            options["rowcap_restricted"] -= own_release
    fund_forgone = {k: v for k, v in fund_quote["forgone"].items() if v} if fund_quote else {}
    if pension_forgone or fund_forgone:
        claims_for_settlement = pen_only_income_cut(claims_for_settlement, pension_forgone, fund_forgone)
    if ss_finance:
        from NativeSSFinance import split_claims
        claims_for_settlement = split_claims(claims_for_settlement, SHARES, FUN, **ss_finance)
    if NativeClearing.original_claims() and year > 2026:
        options = dict(options, clr_memo=False)
    # M24an (default OFF): cash the NFC holds before the year's claims are cleared (opening deposit and financing flows).
    nfc_settlement_funding = (opening_for_settlement["dep"].get("NFC", 0.) + financing.get("NFC", 0.)
                              if os.getenv("SPE_NFC_PRINCIPAL") else None)
    # M24aq (ruling 01; default OFF): the year's NFC principal is not booked before settlement.  The current claims and the
    # recovery of old unpaid are settled from the opening deposit, the other financing and the cash actually received;
    # the principal (already limited to that remainder by PRINCIPAL_JUNIOR) is paid afterwards.  Amounts are not changed here.
    booking = os.getenv("SPE_PRINCIPAL_BOOKING", "")
    if booking not in ("", "AFTER_RECEIPTS"):
        raise ValueError("SPE_PRINCIPAL_BOOKING must be AFTER_RECEIPTS or unset")
    principal_after = 0.
    financing_for_settlement = financing
    if booking:
        import NativePayPolicy
        if "PRINCIPAL_JUNIOR" not in NativePayPolicy.orders() or os.getenv("SPE_NFC_PRINCIPAL"):
            raise ValueError("SPE_PRINCIPAL_BOOKING needs PRINCIPAL_JUNIOR and excludes SPE_NFC_PRINCIPAL")
        principal_after = ledger.sector_acct[(year, "NFC")].get("fin:loan_repay", 0.)
        financing_for_settlement = dict(financing)
        financing_for_settlement["NFC"] = financing.get("NFC", 0.) + principal_after
    closing, result = settlement(
        opening_for_settlement, year, claims_for_settlement, financing_for_settlement, options, SHARES,
        noncash,
        unid_ident_factory({year: nominal}, 642.4147, 10.1608, .5126 + .2332))
    if booking:
        before = closing["dep"]["NFC"]
        closing["dep"]["NFC"] = before - principal_after
        result["annual"]["dep_NFC"] = closing["dep"]["NFC"]
        result["principal_sequence"] = [dict(year=year, opening_deposit=opening_for_settlement["dep"].get("NFC", 0.),
            other_financing=financing_for_settlement.get("NFC", 0.), deposit_after_settlement=before,
            principal_paid=principal_after, closing_deposit=closing["dep"]["NFC"])]
    if nfc_settlement_funding is not None:
        result["nfc_settlement_funding"] = nfc_settlement_funding
    if clearing_records is not None:
        result["clearing_basis"] = clearing_records
    if fin_dividend_limit is not None:
        restore(closing, result, controls, year)
    if ss_institution:
        result["ss_unallocated"] = ss_trace(year, claims, result, financing)
    if os.getenv("SPE_NATIVE_ROW",""):
        from NativeROW import servicing
        result["row_servicing"]=servicing(year,opening,closing,result)
    if external_config is not None and "gov_plan" in external_config:
        from NativeGov import household_wish, tagged_gap
        from NativeSector import mode, opening_budgets
        from fin_sector import shared_budget
        plan = external_config["gov_plan"]
        primary_purchase = plan["hh_actual"]
        hh_cash = max(0.,min(opening["dep"]["HH"],closing["dep"]["HH"]+primary_purchase-external_config["hh_draw"]))
        combined_wish = household_wish("G2",hh_cash,external_config["floor"])
        willingness = combined_wish if os.getenv("SPE_GOV_MARKET")=="G2" else 0.
        nfc_wish=nfc_cash=0.
        if mode() in ("K2","K3"):
            hh_cash=max(0.,opening["dep"]["HH"])
            nfc_cash=max(0.,opening["dep"]["NFC"])
            combined_wish,nfc_wish=opening_budgets(opening,external_config["floor"],external_config["nfc_floor"],nominal)
            willingness=combined_wish
        if os.getenv("SPE_HOUSEHOLD") in ("H2","H3"):
            from NativeHousehold import primary
            # Add back only the same trial's primary debit. No new lending is used for securities.
            hh_cash = max(0.,min(opening["dep"]["HH"],
                                closing["dep"]["HH"] + primary_purchase - external_config["hh_draw"]))
            if os.getenv("SPE_RESEARCH_GOV_HH_YIELD") == "ON":
                import NativeHousehold
                from Research_Closure import effective_rate
                NativeHousehold.P["bond_model_coupon"] = effective_rate(.00698, year)
            choice = primary(hh_cash, external_config["hh_target"], ledger._open[("HH","BOND")][0],
                             plan["offer"], hh_cash)
            if os.getenv("SPE_RESEARCH_GOV_HH_RISK", "") == "ON":
                from household import bond_purchase
                from math import fsum
                unpaid = fsum(c["out"] for c in opening["arrears"] if c["payer"] == "GOV")
                risk = unpaid / max(nominal, 1.)
                quote = float(os.getenv("SPE_RESEARCH_GOV_QUOTE", ".00698"))
                if not 0. <= quote <= .2:
                    raise ValueError("invalid government demand quote")
                multiplier = min(1., quote / (.00698 * (1. + risk)))
                wish = choice["wish"] * multiplier
                choice.update(bond_purchase(wish, plan["offer"], hh_cash, choice["investable"]),
                              research_gov_risk=risk, research_gov_quote=quote,
                              research_gov_multiplier=multiplier)
            result["household_choice"] = choice
            willingness = combined_wish = choice["executed"]
            external_config["sale_room"] = 0.
        _, remaining = shared_budget(combined_wish,[("primary",primary_purchase)])
        external_config["shared_hh_remaining"] = remaining
        closure_trace = []
        if plan["unabsorbed"]>1e-12:
            cf_financing=dict(financing)
            cf_financing["GOV"]+=plan["unabsorbed"]
            _, funded = settlement(opening_for_settlement,year,claims_for_settlement,cf_financing,options,SHARES,noncash,
                unid_ident_factory({year:nominal},642.4147,10.1608,.5126+.2332))
            closure_trace = tagged_gap(result,funded)
        result["government_market"] = dict(hh_cash=hh_cash,hh_wish=min(plan["offer"],willingness),
                                             combined_wish=combined_wish,cash_comparison=closure_trace,
                                             nfc_wish=min(nfc_wish,max(0.,plan["offer"]-willingness)),nfc_cash=nfc_cash)
        closing["native_bond_primary_cum"]=opening.get("native_bond_primary_cum",0.)+primary_purchase
        closing["native_bond_nfc_cum"]=opening.get("native_bond_nfc_cum",0.)+plan["nfc_actual"]
    if external_config is not None:
        from NativeExternal import settle
        settle(os.environ["SPE_EXT_NATIVE"], year, opening, closing, result, nominal, external_config)
        ext = result["external_positions"]
        financing["HH"] -= ext["investor_acquired"]
        financing["NFC"] += ext["investor_acquired"] + ext["bank_acquired"]
        if "sale_room" in external_config:
            from NativeAsset import sale
            sold=sale(ledger,opening,closing,result,external_config,year)
            financing["HH"]-=sold
            result["bond_sale"]["coupon_transferred"]=sold_coupon
    if funding_order is not None:
        finish(year, funding_order, opening, closing, result, financing)
        import NativeROWFunding
        if NativeROWFunding.FA:
            NativeROWFunding.fa_bases(closing, result, nominal)
    if "rowcap_clearing" in result:
        from NativeROWCapacity import finalize
        finalize(opening,closing,result)
        if os.getenv("SPE_ROW_OWN"):
            report = result["rowcap_clearing"]
            own = max(0., report.get("lin_clr_to_row", 0.) - report.get("lin_release", 0.))
            closing["row_own_pending"] = min(own, closing.get("rowcap_restricted", 0.))
            report.update(own_released=own_release, own_pending=closing["row_own_pending"])
    if enterprise_mode:
        import NativePayPolicy
        if NativePayPolicy.dividend_rule():
            closing["nfc_ocf_prior"] = NativePayPolicy.operating_cash(result)
            if NativePayPolicy.dividend_rule() == "FREE":
                closing["nfc_capex_prior"] = NativePayPolicy.capex_cash(result)
        result["enterprise_profit"] = close(year, enterprise_accrual, result, opening, closing)
        if NativePayPolicy.dividend_rule() == "LINTNER":
            from Enterprise import SCHEMA
            nfc = [dict(zip(SCHEMA.split(), r)) for r in result["enterprise_profit"] if r[1] == "NFC"][0]
            earned = nfc["entrepreneurial_profit"] - nfc["tax_accrued"]
            # Accumulated surplus is a trace only; the opening stock is MOF FY2024 retained earnings (accounting basis).
            prior = opening.get("nfc_div_prior", {}).get("surplus", 637.5316)
            closing["nfc_div_prior"] = dict(
                dividend=nfc["dividend_declared"], profit_after_tax=earned,
                cash_before_dividend=nfc["deposits_close"] - nfc["deposits_open"]
                + (nfc["explicit_dividend_paid"] + nfc["explicit_dividend_old_paid"] if year > 2026
                   else nfc["dividend_declared"]),   # 2026 pays it inside property income
                surplus=prior + (earned - nfc["dividend_declared"] if year > 2026 else 0.))
            result["dividend_excess_passed"] = div_passed.get("excess", 0.)
        result["enterprise_tax_target"] = enterprise_tax
    if asset_mode:
        result["domestic_coupon_basis"]=[(year,*r) for r in coupon_basis]
        result["external_asset_income_basis"]=asset_basis
        if asset_mode == "FULL" and native_mode:
            closing["claude_income"] = income_state
            closing["claude_holder"] = holder_stock
            result["holder_equity"] = holder_equity
    if primary:
        reinvest = [row for row in result["noncash"] if row[3] == REINVEST]
        eq = equity_pair(reinvest, year, opening)
        result["reinvest_equity"] = [eq]
        closing["reinvest_assets"],closing["reinvest_liabilities"] = eq[-2:]
    if external_mode:
        result["trade_offset"] = [(year,"NFC","ROW","exports","import_content_of_exports",offset)]
    if accounting:
        from Government import net_claims
        accrued = net_claims(claims)
        transformed = net_claims((p,q,i,a) for _,p,q,i,a,_ in result["ledger"])
        cash = net_claims((p,q,i,a) for _,p,q,i,_,a in result["ledger"])
        paid_old = net_claims((p,q,i,a) for _,p,q,i,_,a in result["repayments"])
        removed = net_claims((p,q,i,a) for _,p,q,i,a in result["noncash"])
        memo = net_claims((p,q,i,a) for _,_,p,q,i,a,_ in result["memo_closure_residual"])
        sectors = set(opening["dep"]) | set(closing["dep"]) | set(accrued) | {"FIN"}
        result["accounting_journal"] = [
            (year,k,accrued[k],transformed[k],cash[k],paid_old[k],financing.get(k,0.),
             removed[k],memo[k]) for k in sorted(sectors)
        ]
    ss_mode=os.getenv("SPE_PUBLIC_SS","")
    if ss_mode:
        from NativeSS import account
        result["public_ss_annual"], result["public_ss_bilateral"] = account(
            year, opening, closing, result, financing, ledger.A["SS"]["OTHER"], ss_mode, pension_drawn, pension_draw)
    # Orders and financing transactions are excluded from the operating-income
    # correction. Repayments move cash without creating new income or output.
    gap = defaultdict(float)
    if closure:
        from Closure import operating_gap
        accepted_gap = operating_gap(claims, result)
        if os.getenv("SPE_WORKINGCAP") in ("BRIDGE", "BOTH"):
            result["wc_original_claims"] = tuple(claims)
        if funding_order is not None:
            accepted_gap["NFC"] += result["row_funding"]["nfc_coupon"]
            accepted_gap["ROW"] -= result["row_funding"]["hh_coupon"] + result["row_funding"]["nfc_coupon"]
            if "fin_coupon" in result["row_funding"]:
                accepted_gap["FIN"] += result["row_funding"]["fin_coupon"]
                accepted_gap["ROW"] -= result["row_funding"]["fin_coupon"]
        if anchor_formation is not None:
            anchor_formation.accept(anchor_tx,anchor_trace)
        return closing, result, accepted_gap
    for _, payer, payee, item, accrued, paid in result["ledger"]:
        if item.startswith(("capex_purchase", "consumption_incl_vat")):
            continue
        gap[payer] += accrued - paid
        gap[payee] -= accrued - paid
    for _, payer, payee, _, _, amount in result["repayments"]:
        gap[payer] -= amount
        gap[payee] += amount
    if anchor_formation is not None:
        anchor_formation.accept(anchor_tx,anchor_trace)
    return closing, result, gap
