"""Conditional output tax on identified domestic insurance medical purchases."""
from math import fsum
from tax_policy import MED, broaden_share_f, vat_in_gross, vat_filing


def medical_tax(year, lines):
    selected = [(accrued,paid) for y,payer,payee,item,accrued,paid in lines
                if y==year and (payer,payee,item)==
                ("SS_MED","NFC","ss_inkind_market_purchases")]
    # Cash-paid portion only: legal delivery status of the unpaid portion is unknown.
    gross=fsum(paid for accrued,paid in selected)
    share=broaden_share_f(year,MED)
    return gross,vat_in_gross(gross*share,.05)


def care_tax(year, lines, theta):
    """M24ao (default OFF, SPE_F_CARE_INKIND): output tax and input credit on long-term care insurance in-kind purchases,
    treated like the insured medical purchases above (cash-paid part only, tax inside the delivered gross, no price pass-through)."""
    gross = fsum(paid for y, payer, payee, item, accrued, paid in lines
                 if y == year and (payer, payee, item) == ("SS_LTC", "NFC", "ss_inkind_market_purchases"))
    share = broaden_share_f(year, MED)
    output = vat_in_gross(gross * share, .05)
    credit = vat_in_gross(theta * gross * share, .05)
    return gross, output, credit


def filing(output_tax, eligible_input_tax):
    # Call only for independently evidenced invoices; this does not authorize a cash refund.
    return vat_filing(output_tax,eligible_input_tax)


class Allocation:
    """One commitment per source year, with finite matched cash and debt."""
    def __init__(self):
        self.committed=set()

    def trial(self, year, f_cash, reference_cash, overlapping, available_cash,
              eligible_debt, beneficiaries_confirmed):
        from math import isfinite
        from tax_policy import RebateLedger
        for x in (f_cash,reference_cash,overlapping,available_cash,eligible_debt):
            if not isfinite(x) or x<0:
                raise ValueError("nonfinite or negative allocation input")
        if year in self.committed:
            raise ValueError("duplicate distribution")
        candidate=RebateLedger().plan(str(year-1),year,f_cash,reference_cash,
                                      overlapping,False,{2:1,3:1,4:1})
        pool=candidate["pool"]
        part=min(pool/2,available_cash/2,eligible_debt) if beneficiaries_confirmed else 0.
        return dict(year=year,pool=pool,rebate=part,repayment=part,deferred=pool-2*part,
                    gov_deposit=-2*part,household_deposit=part,bondholder_deposit=part,
                    gov_debt=-part,bondholder_asset=-part)

    def commit(self, proposal):
        year=proposal["year"]
        if year in self.committed:
            raise ValueError("duplicate distribution")
        self.committed.add(year)

    def discard(self, proposal):
        """Trials hold no mutable balance or source-year registration."""
