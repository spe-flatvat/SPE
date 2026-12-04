"""F fiscal changes applied once to the SQ common ledger."""
from dataclasses import replace

REASONS = {
    "vat": "Same-scale F minus current SQ VAT model; GFS baseline retained",
    "cash_C": "Incremental cash already net of reclassification",
    "B_public": "Public share of B service and administration after overlap removal",
    "education": "Extra education only, net of budget reallocation",
    "training": "Training credit included once as reduced corporate receipts",
    "medical": "Replace covered payer claims within modeled GFS medical component",
    "medical_program": "Government medical delta net of claims, transfer and partial interest",
    "private_pension_tax": "Identified national/private pension tax relief and payout or local tax relief",
    "employment": "Modeled public hiring subsidy and foreign employment program",
    "hh_tax": "Fixed household incidence sensitivity, not adopted",
    "pension_contribution": "Identified statutory public pension contribution delta",
    "pension_benefit": "Public earnings-pension benefit delta, net of legacy overlap",
    "hh_pension": "Illustrative employee public pension contribution sensitivity",
    "hh_B": "Fixed household government program B sensitivity",
}
UNASSIGNED = {
    "insurer_contribution_loss_trn": "A and fund premium loss; insurer-to-GFS perimeter unresolved",
    "government_backfill_trn": "Government A/fund leg identified; insurer GFS counterparty unresolved",
    "insurer_program_spending_trn": "B insurer program; insurer GFS perimeter unresolved",
    "AB_C_income_local_tax_delta_trn": "ABC income/local split and covered tax base unresolved",
    "pension_public_tax_delta_trn": "Public pension tax split unresolved",
    "foreign_contribution_delta_trn": "Foreign program contribution coverage unresolved",
    "elder_contribution_delta_trn": "Older-worker program contribution overlap unresolved",
    "elder_pension_support_trn": "Pension support counterpart unresolved",
    "government_insurer_transfer_delta_trn": "Matched in F partial account only",
    "premium_payment_delta_trn": "Medical premium coverage unresolved",
    "medical_financing_premium_trn": "Medical financing premium coverage unresolved",
    "medical_financing_direct_tax_trn": "Financing tax instrument undefined",
    "medical_other_spending_crowded_trn": "Crowding amount retained in partial financing; spending item undefined",
    "government_purchase_benefit_trn": "VAT purchasing relief payer and GFS expense overlap unresolved",
    "insurer_VAT_balance_delta_trn": "VAT insurer coverage unresolved",
    "bond_end_trn": "Education debt additionality unresolved",
    "bond_interest_trn": "Education interest overlap unresolved",
    "medical_policy_debt_stock_trn": "Medical debt additionality unresolved",
    "medical_policy_financial_asset_stock_trn": "Medical asset additionality unresolved",
    "medical_policy_interest_trn": "Medical interest overlap unresolved",
    "VAT_price_effect_trn": "Household basket only",
    "household_wage_allocation_trn": "Already feeds F macro; no second wage addition",
    "corporate_tax_delta_trn": "Fixed F tax diagnostic; independent GFS tax bridge unavailable",
    "corporate_credit_trn": "Fixed F tax diagnostic; independent GFS tax bridge unavailable",
}


def apply(rt, assembled, sector, year, policy, incidence, medical_factor, record):
    assembled = dict(assembled, education=0.0)
    entries = {key: rt.Entry(key, year, sector, key, rt.EXTERNAL,
                            "in" if key in rt.PRIMARY_RECEIPTS else "out", amount,
                            "fixed SQ GFS rules", key, "non_adopted")
               for key, amount in assembled.items()}
    changes = []

    def change(flow, category, amount, source, operation="delta"):
        baseline = entries[category]
        entry = replace(baseline, amount=amount, source=source)
        result, = rt.build_ledger([baseline], [(operation, entry)])
        entries[category] = result
        changes.append(dict(flow=flow, scope=sector, category=category, side=entry.side,
                            counterparty=entry.counterparty, coverage=entry.coverage,
                            source=source, operation=operation, baseline=baseline.amount,
                            supplied=amount, booked_delta=result.amount-baseline.amount,
                            result=result.amount, rationale=REASONS[flow], state="NON_ADOPTED"))

    p = policy
    if p is not None:
        vat = p["VAT_F_minus_current_SQ_trn"]
        national = p["VAT_national_reference_trn"]/p["modeled_VAT_trn"]
        if sector in ("CENTRAL", "LOCAL"):
            change("vat", "consumption_tax", vat*(national if sector=="CENTRAL" else 1-national),
                   "VAT_F_minus_current_SQ_trn and VAT_national_reference_trn/modeled_VAT_trn")
            change("private_pension_tax", "income_tax",
                   p["private_payout_tax_trn"]-p["private_income_tax_relief_trn"] if sector=="CENTRAL"
                   else -p["private_local_tax_relief_trn"], "F identified private pension tax components")
        if sector=="CENTRAL":
            change("cash_C", "cash_benefits", p["C_cash_trn"], "C_cash_trn")
            change("B_public", "other_primary_expense",
                   p["government_program_spending_trn"]-p["C_cash_trn"]-p["government_backfill_trn"],
                   "government_program_spending_trn less C and A/fund backfill")
            change("education", "education", p["net_additional_education_spend_trn"],
                   "net_additional_education_spend_trn")
            change("training", "corporate_tax", -p["training_credit_trn"], "training_credit_trn")
            change("employment", "other_primary_expense",
                   p["foreign_government_cost_trn"]+p["elder_hiring_subsidy_trn"],
                   "foreign_government_cost_trn+elder_hiring_subsidy_trn")
            change("medical_program", "other_primary_expense", p["government_cost_delta_trn"]
                   -p["public_clinical_payment_delta_trn"]-p["government_insurer_transfer_delta_trn"]
                   -p["medical_policy_interest_trn"]+p["medical_other_spending_crowded_trn"],
                   "government_cost_delta_trn net of claims, internal backfill, interest and crowding")
        if sector=="SOCIAL_SECURITY":
            change("pension_contribution", "social_contributions", p["pension_reform_contribution_delta_trn"],
                   "pension_reform_contribution_delta_trn")
            change("pension_benefit", "cash_benefits", p["pension_reform_payment_delta_trn"],
                   "pension_reform_payment_delta_trn")
            change("medical", "medical", assembled["medical"]*medical_factor,
                   "baseline_insurance_and_public_model_trn plus public and insurer clinical payment deltas",
                   "replace")
    if incidence is not None:
        h = incidence
        if sector in ("CENTRAL", "LOCAL"):
            change("hh_tax", "income_tax", h["national_tax_delta" if sector=="CENTRAL" else "local_tax_delta"],
                   "fixed F household incidence")
        if sector=="SOCIAL_SECURITY":
            change("hh_pension", "social_contributions", h["pension_delta"], "fixed employee pension incidence")
        if sector=="CENTRAL":
            # Fixed incidence government gap includes taxes, A, B and C.
            b = h["government_gap_delta"]+h["national_tax_delta"]+h["local_tax_delta"]-h["A_delta"]-h["C_delta"]
            change("hh_B", "other_primary_expense", b, "government_gap_delta bridge")
    record.extend(changes)
    return tuple(entries.values())
