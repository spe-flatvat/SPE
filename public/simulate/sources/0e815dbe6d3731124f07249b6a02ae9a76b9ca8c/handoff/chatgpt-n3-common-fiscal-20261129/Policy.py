"""Map identified N3 policy deltas into the common GFS ledger."""
from dataclasses import replace

# category, sector rule, source units are nominal JPY trillion
FLOWS = {
    "VAT": ("consumption_tax", "shares", "covered VAT delta versus fixed SQ tariff reference"),
    "LABOUR_BUSINESS_TAX": ("income_tax", "shares", "synthetic labour/business direct delta net of modeled baseline"),
    "FINANCIAL_TAX": ("income_tax", "shares", "synthetic financial income delta; joint tax base remains unverified"),
    "DIVIDEND_TAX": ("income_tax", "shares", "incremental dividend withholding separated from business tax"),
    "CORPORATE_TAX": ("corporate_tax", "shares", "modeled corporate net delta on lagged profit base"),
    "REPORTED_ESTATE_TAX": ("other_tax", "CENTRAL", "difference on reported estates; gift base unknown"),
    "PUBLIC_PENSION": ("cash_benefits", "SOCIAL_SECURITY", "covered public benefit reduction"),
    "PENSION_DIVERSION": ("social_contributions", "SOCIAL_SECURITY", "loss of existing public receipts to unclassified fund"),
    "PUBLIC_PAYROLL": ("other_consumption", "CENTRAL", "incremental employee compensation; conditional government attribution"),
    "IN_KIND": ("other_primary_expense", "CENTRAL", "incremental public in-kind services; conditional government attribution"),
    "MEDICAL_CLAIMS": ("medical", "SOCIAL_SECURITY", "replacement ratio of covered claims excluding household patient charges"),
    "MEDICAL_PROGRAM": ("other_primary_expense", "CENTRAL", "medical-only changes excluding claims, internal transfers, interest and unidentified spending substitution"),
    "HYPOTHETICAL_I": ("capital_formation", "CENTRAL", "existing representative branch final public investment amount; central comparison attribution only"),
}

REFERENCE = {
    "premium_payment_delta_trn": ("INSURER_UNASSIGNED", "PREMIUM", "GFS perimeter and premium rates unresolved"),
    "premium_relief_trn": ("INSURER_UNASSIGNED", "PREMIUM", "GFS perimeter unresolved"),
    "EITC_baseline_trn": ("UNASSIGNED", "CASH_BENEFIT", "baseline not identified"),
    "gift_tax_delta_trn": ("UNASSIGNED", "TAX", "gift scope unresolved"),
    "medical_financing_direct_tax_trn": ("UNASSIGNED", "TAX", "tax instrument unassigned"),
    "medical_financing_premium_trn": ("INSURER_UNASSIGNED", "PREMIUM", "GFS perimeter unresolved"),
    "medical_other_spending_crowded_trn": ("UNASSIGNED", "PRIMARY_EXPENSE", "spending counterpart unidentified"),
    "government_insurer_transfer_delta_trn": ("GOVERNMENT_TO_INSURER", "TRANSFER_OUT", "matched F/SQ-style partial payer account only; GFS counterpart unidentified"),
    "insurer_transfer_receipt_delta_trn": ("INSURER_FROM_GOVERNMENT", "TRANSFER_IN", "matched partial payer account only; GFS counterpart unidentified"),
    "pension_fund_stock_trn": ("UNCLASSIFIED_FUND", "FINANCIAL_ASSET_STOCK", "public/private control unresolved"),
    "pension_fund_payout_trn": ("UNCLASSIFIED_FUND", "FUND_PAYMENT", "no GFS public pension treatment inferred"),
    "pension_return_trn": ("UNCLASSIFIED_FUND", "INVESTMENT_INCOME", "domestic counterpart; excluded from common interest"),
    "semi_med_fund_asset_trn": ("UNCLASSIFIED_FUND", "FINANCIAL_ASSET_STOCK", "public/private control unresolved"),
    "medical_policy_financial_asset_stock_trn": ("UNASSIGNED", "FINANCIAL_ASSET_STOCK", "stock additionality unresolved"),
    "medical_policy_debt_stock_trn": ("UNASSIGNED", "FINANCIAL_DEBT_STOCK", "stock additionality unresolved"),
    "medical_policy_interest_trn": ("UNASSIGNED", "INTEREST", "overlap with common signed interest unknown"),
    "foreign_cost_unallocated_trn": ("UNASSIGNED", "PRIMARY_EXPENSE", "foreign program amount not established"),
    "patient_payment_delta_trn": ("HOUSEHOLD", "PATIENT_PAYMENT", "outside GFS government medical claims"),
}

SOURCES = {
    "VAT": "native VAT direct tax + lagged VAT rebase − common SQ direct tax",
    "LABOUR_BUSINESS_TAX": "midpoints policy_labour_business_flat30_tax_delta_trn",
    "FINANCIAL_TAX": "midpoints policy_household_financial20_tax_delta_trn",
    "DIVIDEND_TAX": "midpoints dividend × 20%",
    "CORPORATE_TAX": "midpoints policy_corporate_tax_delta_trn",
    "REPORTED_ESTATE_TAX": "midpoints policy_wealth_tax_delta_trn plus estate price adjustment",
    "PUBLIC_PENSION": "midpoints policy_pension_benefit_delta_trn",
    "PENSION_DIVERSION": "annual pension_contribution_trn with public sign reversed",
    "PUBLIC_PAYROLL": "midpoints policy_public_payroll_delta_trn",
    "IN_KIND": "midpoints policy_in_kind_trn",
    "MEDICAL_CLAIMS": "native payer split versus existing SQ reference claims",
    "MEDICAL_PROGRAM": "N3 vs SQ medical-only cost less claims/transfer/interest/crowding",
    "HYPOTHETICAL_I": "fixed R100_I Allocation_Bridge spending_I_nominal_trn",
}


def apply(rt, baseline, sector, year, flows, weights):
    entries = {key: rt.Entry(key, year, sector, key, rt.EXTERNAL,
                            "in" if key in rt.PRIMARY_RECEIPTS else "out", value,
                            "SQ common GFS", key, "non_adopted")
               for key, value in baseline.items()}
    mapping = []
    for label, amount in flows.items():
        category, routing, reason = FLOWS[label]
        weight = weights[category].get(sector,0) if routing=="shares" else float(sector==routing)
        if weight==0:
            continue
        old = entries[category]
        op = "replace" if label=="MEDICAL_CLAIMS" else "delta"
        supplied = old.amount*amount if op=="replace" else weight*amount
        new, = rt.build_ledger([old],[(op,replace(old,amount=supplied,source=SOURCES[label]))])
        entries[category] = new
        mapping.append(dict(flow=label,source=SOURCES[label],scope=sector,category=category,side=old.side,
                            counterparty=old.counterparty,coverage=old.coverage,operation=op,
                            baseline=old.amount,raw_policy_value=amount,allocation_weight=weight,
                            supplied=supplied,booked_delta=new.amount-old.amount,result=new.amount,
                            unit=old.unit,basis=reason,state="NON_ADOPTED",
                            attribution="FIXED_2026_GFS_SHARE" if routing=="shares" else "CONDITIONAL_COMPARISON_SCOPE"))
    return tuple(entries.values()), mapping
