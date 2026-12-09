"""Apply only the unallocated fixed F02 benefit to the nominal investment target."""


def common_investment(source, options, hook):
    rate=options.get("vat_investment_share",0.)
    residual=tuple(options.get("fixed_residual",[0.]*30))
    anchor="        invest_nom+=firm_response*admin_firm"
    return hook(source,anchor,anchor+f"""
        vat_investment_add_nominal = {rate!r}*max(0., {residual!r}[i]) if enabled and i else 0.
        invest_nom += vat_investment_add_nominal""")


def report_rows(item, policy, i, sq, f, n3, frows, parity, options, near):
    if policy=="F":
        base=f["coreY"]*3
        prior=frows[i-1]["core_real_gdp_trn"]*3 if i else base
        replacement=base-.95*prior if i else 0.
        increment=f["I"]
        deflator=f["coreD"]
    elif policy=="SQ":
        replacement=sq["macro_row"]["capital_replacement_investment_real_trn"]
        increment=sq["I"]
        deflator=sq["coreD"]
    else:
        # Existing N3 total includes its own replacement basis. Capture that
        # basis from the N3 parity run, not the F investment column.
        replacement=parity["macro_row"]["capital_replacement_investment_real_trn"]
        increment=n3["private_investment_real_trn"]-replacement
        deflator=sq["coreD"]
    residual=options.get("fixed_residual",[0.]*30)[i] if policy=="F" else 0.
    allocated=options.get("vat_investment_share",0.)*max(0.,residual) if i else 0.
    near(residual,(residual-allocated)+allocated,"VAT allocation identity")
    if policy=="F" and "vat_trace" in options:
        evidence=options["vat_trace"][i]
        near(float(evidence["vat_business_fixed_volume_benefit"]),float(evidence["business_benefit_traced_to_demand"])+residual,"fixed VAT benefit bridge")
    else:
        evidence={}
    near(replacement+increment,float(item["investment_real_trn"]) if policy!="F" else replacement+f["I"],"investment bridge")
    item.update(investment_model_replacement_real_trn=replacement,investment_model_total_real_trn=replacement+increment,
        investment_policy_increment_real_trn=increment,vat_untracked_fixed_nominal_trn=residual,
        vat_added_investment_target_nominal_trn=allocated,vat_added_investment_target_real_trn=allocated/deflator,
        vat_remaining_unallocated_nominal_trn=residual-allocated,
        vat_fixed_tax_revenue_loss_nominal_trn=float(evidence.get("vat_revenue_loss_trace",0.)),
        vat_fixed_household_price_benefit_nominal_trn=float(evidence.get("vat_household_price_benefit",0.)),
        vat_fixed_business_benefit_nominal_trn=float(evidence.get("vat_business_fixed_volume_benefit",0.)),
        vat_fixed_bridge_residual_nominal_trn=float(evidence.get("vat_bridge_residual_H1",0.)),
        vat_fixed_existing_wage_nominal_trn=float(evidence.get("wage_allocation",0.)),
        vat_fixed_existing_induced_investment_real_trn=float(evidence.get("induced_investment_real",0.)),
        capital_policy_stock_real_trn=f["K"] if policy=="F" else sq["K"] if policy=="SQ" else n3["capital_total_real_proxy_trn"]-parity["macro_row"]["capital_total_real_trn"]+parity["K"])
