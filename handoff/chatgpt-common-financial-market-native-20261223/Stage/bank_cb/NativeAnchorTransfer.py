"""Formation of the 2026 anchor claims, upstream of cash settlement."""
from math import fsum, isclose
import os

from gov_transfer import TransferLedger
from IncomeProduction import payroll_split

ENABLED = os.getenv("SPE_ANCHOR_FORMATION","") == "ON"
YEAR = 2026
SOURCE = "fixed fiscal 2026 scope budget / IncomeProduction"
GOV_OUT = ("GOV","UNID","gov_expenditure_unclassified_payee")
GOV_IN = ("UNID","GOV","other_revenue_unclassified_payer")
WAGE = ("NFC","HH","wage")
EMP = ("NFC","SS","employer_contribution")
DEM = ("UNID","NFC","demand_remainder_unidentified")
NATURES = {"dividends":"DIVIDEND","quasicorporate_income":"PROPERTY_INCOME",
           "investment_income":"PROPERTY_INCOME","land_rent":"PROPERTY_INCOME",
           "sales":"SALES","fines":"FINE","other_transfer":"OTHER_TRANSFER","insurance":"OTHER_REVENUE"}


def equal(a,b,key):
    if not isclose(a,b,rel_tol=0.,abs_tol=1e-8):
        raise ValueError((key,a,b))


class AnchorFormation:
    def __init__(self,payroll,supplies,import_share,revenue,shares):
        if min(payroll,supplies,revenue)<0 or not 0<=import_share<=1:
            raise ValueError("invalid fixed fiscal totals")
        self.payroll=payroll
        self.domestic_supplies=supplies*(1-import_share)
        self.supplies_unassigned=supplies-self.domestic_supplies
        self.revenue=revenue
        self.shares=dict(shares)
        self.book=TransferLedger(enabled=True)
        self.rows=[]

    def prepare(self,claims):
        if YEAR in self.book.years:
            raise ValueError("anchor claims already formed")
        by_key={}
        for payer,payee,item,amount in claims:
            key=(payer,payee,item)
            by_key.setdefault(key,[]).append(amount)
        def unique(key):
            values=by_key[key]
            if len(values)!=1:
                raise ValueError(("nonunique anchor source",key,values))
            return values[0]
        wages,employer=unique(WAGE),unique(EMP)
        imputed=unique(("UNID","SS","imputed_contribution_unclassified_payer"))
        direct_wage,direct_emp,imputed_gov=payroll_split(self.payroll,wages+employer+imputed,employer,imputed)
        connected=direct_wage+direct_emp+self.domestic_supplies
        government_out, receipts, residual=unique(GOV_OUT),unique(GOV_IN),unique(DEM)
        if min(government_out-connected,residual-connected,wages-direct_wage,employer-direct_emp)<0:
            raise ValueError("cannot remove duplicate anchor amounts")
        tx=self.book.trial()
        replacements=[]
        try:
            def split(original,nature,legs):
                value=unique(original)
                parent=dict(id=original[2],payer=original[0],payee=original[1],
                            nature=nature,accrued=value,cash=0.)
                parts=[dict(payer=p,payee=q,nature=kind,accrued=x,cash=0.,key=evidence)
                       for p,q,item,kind,x,evidence in legs]
                tx.add_split(YEAR,parent,parts)
                replacements.extend((p,q,item,x) for p,q,item,_,x,_ in legs if x>0.)
            split(GOV_OUT,"UNCLASSIFIED_OUTLAY",[
                ("GOV","HH","government_cash_wage","WAGE",direct_wage,"2026:payroll:wage"),
                ("GOV","SS","employer_contribution","CASH_TRANSFER",direct_emp,"2026:payroll:employer"),
                ("GOV","NFC","gov_supplies_via_producer_aggregate","INTERMEDIATE",self.domestic_supplies,"2026:supplies:domestic"),
                (*GOV_OUT,"UNCLASSIFIED_OUTLAY",government_out-connected,None)])
            legs=[]
            remaining=receipts
            for label,share in self.shares.items():
                kind=label.removeprefix("government_").removesuffix("_unidentified_payer")
                part=min(remaining,self.revenue*share)
                legs.append(("UNID","GOV",label,NATURES[kind],part,f"2026:gsf:{kind}"))
                remaining-=part
            legs.append((*GOV_IN,"OTHER_REVENUE",remaining,None))
            split(GOV_IN,"OTHER_REVENUE",legs)
            replaced=[(p,q,item,amount) for p,q,item,amount in claims if (p,q,item) not in
                      (GOV_OUT,GOV_IN,WAGE,EMP,DEM)]
            replaced.extend(replacements)
            replaced.extend([(*WAGE,wages-direct_wage),(*EMP,employer-direct_emp),(*DEM,residual-connected)])
            equal(fsum(x[3] for x in replaced if x[0]=="GOV"),fsum(x[3] for x in claims if x[0]=="GOV"),
                  "government accrued expenditure")
            equal(fsum(x[3] for x in replaced if x[1]=="GOV"),fsum(x[3] for x in claims if x[1]=="GOV"),
                  "government accrued receipts")
            equal((wages-direct_wage)+direct_wage,wages,"wage nonduplication")
            equal((employer-direct_emp)+direct_emp,employer,"employer contribution nonduplication")
            equal((residual-connected)+connected,residual,"government demand displaces anchor remainder")
        except Exception:
            tx.discard()
            raise
        return replaced,tx,dict(year=YEAR,government_payroll_budget=self.payroll,public_wage=direct_wage,
            public_employer=direct_emp,public_imputed_held=imputed_gov,
            public_domestic_supplies=self.domestic_supplies,foreign_or_unmapped_supplies_held=self.supplies_unassigned,
            anchor_demand_original=residual,anchor_demand_residual=residual-connected,identified_demand=connected,
            nfc_wage_original=wages,nfc_wage_revised=wages-direct_wage,
            nfc_employer_original=employer,nfc_employer_revised=employer-direct_emp,
            government_outlay_original=government_out,government_outlay_residual=government_out-connected,
            non_tax_original=receipts,non_tax_residual=remaining,commits=1)

    def accept(self,tx,record):
        tx.commit(YEAR)
        self.rows.append(record)
