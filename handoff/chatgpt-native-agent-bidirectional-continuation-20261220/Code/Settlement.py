"""Optional accrual-to-cash separation with bilateral unpaid claims."""
from collections import defaultdict


def settle(ledger, tolerance=1e-10):
    """Clear annual gross payment obligations proportionally per payer.

    Explicit financing is taken from the native ledger. FIN is its payment
    issuer. Unmapped CLR payments keep their original named counterparties.
    """
    sectors = tuple(ledger.A)
    cash_sectors = tuple(s for s in sectors if s != "FIN")
    claims = [(payer, payee, item, amount)
              for year, payer, payee, item, amount in ledger.flows
              if year == ledger.year and payer != payee]
    outgoing = defaultdict(float)
    net = defaultdict(float)
    for payer, payee, _, amount in claims:
        outgoing[payer] += amount
        net[payer] -= amount
        net[payee] += amount
    funding = {s: ledger.A[s]["DEP"] - net[s] for s in cash_sectors}
    deficits = [(ledger.year,s,funding[s]) for s in cash_sectors if funding[s] < -tolerance]
    fraction = dict.fromkeys(sectors, 1.)
    for _ in range(20000):
        incoming = defaultdict(float)
        for payer, payee, _, amount in claims:
            incoming[payee] += fraction[payer] * amount
        guess = {s: max(0., min(1., (funding[s] + incoming[s])/outgoing[s]))
                 for s in cash_sectors if outgoing[s]}
        maximum = max((outgoing[s] * abs(fraction[s] - v) for s,v in guess.items()), default=0.)
        fraction.update(guess)
        if maximum <= tolerance:
            break
    else:
        raise RuntimeError(f"Cash clearing did not converge for {ledger.year}")
    unpaid = []
    for payer, payee, item, amount in claims:
        arrears = amount * (1-fraction[payer])
        if arrears:
            unpaid.append((ledger.year, payer, payee, item, amount, arrears))
            ledger._dep(payer, arrears, item)
            ledger._dep(payee, -arrears, item)
    return unpaid, deficits
