"""Use Claude's allocator for native government issue orders."""
from math import fsum

from finmarket import bank_underwrite, gov_issue_room, run_round, securities_entries
from hhasset import balanced

TOL = 1e-8


def targets(plan, bank_approval, hh_approval, hh_cash, nfc_approval, nfc_cash):
    # Retain the fixed native order HH -> NFC -> FIN. The bank quote has
    # already passed the common loan/securities capacity screen.
    supply = plan["offer"]
    round_ = run_round(["GOV"], {"GOV": supply},
                       {"GOV": [{"buyer": "HH", "approved": hh_approval, "priority": 0},
                                {"buyer": "NFC", "approved": nfc_approval, "priority": 1}]},
                       {"HH": hh_cash, "NFC": nfc_cash}, {"GOV": "GOV"})
    placed = round_["executed"]["GOV"]
    room = round_["supply_left"]["GOV"]
    bank = bank_underwrite(room, bank_approval)["underwritten"]
    return bank, placed["HH"], placed["NFC"]


def settlement_check(plan, native_raised, native_entries):
    """Validate the paid leg, without making a second cash or ledger posting."""
    entries = []
    posted = []
    for key, holder in (("hh", "HH"), ("nfc", "NFC"), ("fin", "FIN"), ("ins", "INS_PENSION")):
        amount = plan[key + "_actual"]
        posted.append(amount)
        if amount:
            kind = "NEW_ISSUE_BANK_DEPOSIT" if key == "fin" else "NEW_ISSUE_CASH"
            entries.extend(securities_entries(kind, holder, "GOV", amount))
    if not balanced(entries):
        raise ValueError("common market issue ledger does not balance")
    amount = fsum(posted)
    if abs(amount-native_raised) > TOL or (native_raised > TOL and not native_entries):
        raise ValueError("native posting differs from market allocation")
    return gov_issue_room(plan["offer"], min(amount, plan["offer"]))
