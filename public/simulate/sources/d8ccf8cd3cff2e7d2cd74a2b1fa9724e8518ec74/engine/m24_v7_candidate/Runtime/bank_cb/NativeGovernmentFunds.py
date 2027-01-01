"""Observe scoped fiscal positions alongside accepted native cash and liabilities."""
import math
import os

from gov_funds import GovFunds, SCOPES, funding_position, reclassify_total, scope_year

ENABLED = os.getenv("SPE_GOV_FUNDS", "") == "ON"
SS = ("SS_PEN", "SS_MED", "SS_LTC", "SS_OTH")
TOL = 1e-8


def total(mapping, accounts, key=""):
    return math.fsum(mapping[key + account] for account in accounts)


def require_close(actual, expected, label):
    if not math.isclose(actual, expected, abs_tol=TOL, rel_tol=0.):
        raise ValueError((label, actual, expected))


class NativeGovernmentFunds:
    def __init__(self, opening):
        self.fund = GovFunds({"SOCIAL_SECURITY": max(0.,total(opening["dep"], SS))}, enabled=True)
        self.scope_rows = []
        self.cash_rows = []

    def accept(self, year, opening, trial, fiscal, rules, ratio):
        closing, settlements, ledger = trial.cash_state, trial.cash_result, trial.led
        annual = settlements["annual"]
        journal = {line[1]: line for line in settlements["accounting_journal"]}
        cash = {}
        for name, accounts in (("GOV_CENTRAL_LOCAL_POOL", ("GOV",)), ("SOCIAL_SECURITY", SS)):
            start = total(opening["dep"], accounts)
            end = total(closing["dep"], accounts)
            assert min(start, end) >= -TOL
            incoming = total(annual, accounts, "cash_in_")
            outgoing = total(annual, accounts, "cash_out_")
            old = math.fsum(journal[k][5] for k in accounts if k in journal)
            finance = math.fsum(journal[k][6] for k in accounts if k in journal)
            # Cash movements already include settled outlays. Asset acquisition
            # and drawdown from the forecast are not additional cash entries.
            realized = scope_year(max(0., start), incoming, outgoing, financing_net=finance, old_cash_net=old)
            require_close(realized["paid"], outgoing, name)
            require_close(realized["close"], end, name)
            account = "SS" if name == "SOCIAL_SECURITY" else "GOV"
            require_close(ledger.A[account]["DEP"], end, account)
            opening_payables = math.fsum(x["out"] for x in opening["arrears"] if x["payer"] in accounts)
            closing_payables = math.fsum(x["out"] for x in closing["arrears"] if x["payer"] in accounts)
            cash[name] = dict(year=year, account=name, account_open=start, deposits_close=end,
                              current_receipts=incoming, current_disbursements=outgoing,
                              old_cash_net=old, financing_net=finance,
                              payables_open=opening_payables, payables_close=closing_payables,
                              account_delta=end-start, cash_identity=end-realized["close"],
                              gross_new_deposit_posting=0.,
                              observed_deposit_counterparty="FIN_AGGREGATE_EXISTING_LEDGER")
        # The native balance sheet carries the existing aggregate FIN liability.
        liability = ledger.L["FIN"]["DEP"]
        all_deposits = math.fsum(b["DEP"] for name,b in ledger.A.items() if name!="FIN")
        require_close(liability, all_deposits, "FIN deposit liability")
        for row in cash.values():
            row.update(fin_deposit_liability_close=liability,fin_deposit_counterparty_residual=liability-all_deposits)

        # Scope budgets carry both margins but no bilateral allocation matrix.
        # Check the existing consolidation without manufacturing counterparties.
        acc_in = {s: rules[s]["transfer_in"]*ratio for s in SCOPES}
        acc_out = {s: rules[s]["transfer_out"] for s in SCOPES}
        require_close(math.fsum(acc_in.values()),math.fsum(acc_out.values()),"existing transfer margins")
        union = fiscal["GENERAL_GOVERNMENT"]
        for key,transfers in (("primary_revenue",acc_in),("primary_expenditure",acc_out)):
            require_close(math.fsum(fiscal[s][key] for s in SCOPES)-math.fsum(transfers.values()),
                          union[key],key)
        assert reclassify_total(cash["GOV_CENTRAL_LOCAL_POOL"]["account_open"], None) is None

        tx = self.fund.trial()
        rows = []
        try:
            for scope in SCOPES:
                f = fiscal[scope]
                balance = f["pb"] - f["interest_paid"] + f["interest_received"]
                position = funding_position(balance, f["net_financing"]-f.get("arrears_financing",0.))
                require_close(position["unallocated"], f["unallocated_cash"], scope)
                require_close(position["uncovered"], f["uncovered_need"], scope)
                debt = f["debt_close"] - f["debt_open"]
                require_close(debt, f["net_issuance"]-f["net_redemption"], scope)
                require_close(f["assets_close"], f["assets_open"]-f["asset_drawdown"]+f["asset_acquisition"],scope)
                ss = cash["SOCIAL_SECURITY"] if scope=="SOCIAL_SECURITY" else {}
                if ss:
                    require_close(self.fund.stock[scope],ss["account_open"],scope)
                # The received stock can be slightly negative within the
                # native arithmetic tolerance. Normalize only the audit shadow
                # stock, retaining the exact received value in the cash output.
                movement = max(0.,ss["deposits_close"])-self.fund.stock[scope] if ss else 0.
                tx.post(year,scope,"ACCEPTED_NATIVE_FISCAL_SCOPE",movement,position["surplus"])
                rows.append(dict(year=year,scope=scope,primary_revenue=f["primary_revenue"],
                    primary_expenditure=f["primary_expenditure"],tax_accrued=f["tax"],pb=f["pb"],
                    interest_paid=f["interest_paid"],interest_received=f["interest_received"],balance=balance,
                    assets_open=f["assets_open"],assets_close=f["assets_close"],
                    asset_acquisition=f["asset_acquisition"],asset_drawdown=f["asset_drawdown"],
                    debt_open=f["debt_open"],debt_close=f["debt_close"],net_financing=f["net_financing"],
                    net_issuance=f["net_issuance"],net_redemption=f["net_redemption"],
                    transfer_in_accrued=acc_in[scope],transfer_out_accrued=acc_out[scope],
                    bilateral_transfer_mapping=None,scope_tax_cash=None,
                    surplus_unallocated=position["surplus"],funding_uncovered=position["uncovered"],
                    unallocated_cash=position["unallocated"],memo_open=self.fund.memo[scope],
                    realized_deposits_open=ss.get("account_open"),realized_deposits_close=ss.get("deposits_close"),
                    realized_cash_in=ss.get("current_receipts"),realized_cash_out=ss.get("current_disbursements"),
                    realized_old_cash_net=ss.get("old_cash_net"),realized_financing=ss.get("financing_net"),
                    cash_payables_open=ss.get("payables_open"),cash_payables_close=ss.get("payables_close"),
                    new_scope_deposit_posting=0.,surplus_asset_form=None))
        except Exception:
            tx.discard()
            raise
        closed = tx.commit(year)
        require_close(closed["stock"]["SOCIAL_SECURITY"],cash["SOCIAL_SECURITY"]["deposits_close"],"SS committed")
        for row in rows:
            row["memo_close"] = closed["memo"][row["scope"]]
            row["committed"] = 1
        self.scope_rows.extend(rows)
        self.cash_rows.extend(cash.values())
