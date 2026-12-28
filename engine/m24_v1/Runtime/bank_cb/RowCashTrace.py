"""Read-only settlement routing evidence from actual accepted FCE postings."""
from collections import defaultdict
from math import fsum
from types import FunctionType


def observed_settler(settle_year, engine):
    def observe(state, year, claims, financing, *args, **kwargs):
        recovery = []
        bond_service = {}
        capacity = {}

        class ObservedEngine(engine):
            def step(self, settlement_year):
                super().step(settlement_year)
                recovery.extend(self.row_recovery_cash)
                bond_service.update(self.row_bond_service)
                capacity.update(getattr(self,"rowcap_clearing",{}))

        scope = dict(settle_year.__globals__, Engine=ObservedEngine)
        settle = FunctionType(settle_year.__code__, scope, "settle_year", settle_year.__defaults__)
        closing, result = settle(state, year, claims, financing, *args, **kwargs)
        result["row_recovery_cash"] = recovery
        if bond_service:
            result["row_bond_service"] = bond_service
        if capacity:
            result["rowcap_clearing"] = capacity
        return closing, result

    return observe


def summary(result, opening, closing):
    """Report current exports and vintage recovery without combining the two."""
    annual = result["annual"]
    current = [line for line in result["ledger"] if line[1:4] == ("ROW", "NFC", "exports")]
    imports = [line for line in result["ledger"] if line[1:4] == (
        "NFC", "ROW", "import_content_of_exports")]
    recovery = result["row_recovery_cash"]
    old = defaultdict(list)
    for _, _, holder, item, _, cash in recovery:
        if item == "exports":
            old[holder].append(cash)
    row_net_current = (
        fsum(line[-1] for line in result["ledger"] if line[2] == "ROW")
        - fsum(line[-1] for line in result["ledger"] if line[1] == "ROW")
    )
    return {
        "row_opening_model_deposit": opening["dep"]["ROW"],
        "row_closing_model_deposit": closing["dep"]["ROW"],
        "row_current_cash_net": row_net_current,
        "row_current_export_invoice": fsum(line[-2] for line in current),
        "row_current_export_cash": fsum(line[-1] for line in current),
        "row_linked_import_invoice": fsum(line[-2] for line in imports),
        "row_linked_import_cash": fsum(line[-1] for line in imports),
        "row_old_export_cash_received_by_nfc": fsum(old["NFC"]),
        "row_old_export_cash_received_by_fin": fsum(old["FIN"]),
        "row_old_export_cash_received_by_other": fsum(
            value for holder, values in old.items() if holder not in {"NFC", "FIN"} for value in values
        ),
        "row_old_all_cash_disbursed": fsum(line[-1] for line in recovery),
        "row_bop_auto_funding": annual["bop_ca_financed"],
    }
