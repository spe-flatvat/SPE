"""Connect lagged economic capacity to the existing recovery and R2 constraints."""
from Patch import one


def project_inputs(payload, policy, config):
    macro = [r for r in payload["c5"] if r["policy"] == policy]
    if [int(r["year"]) for r in macro] != list(range(2026, 2056)):
        raise ValueError(("B8 macro headroom coverage",policy))
    headroom = [max(0.,r["potential"]-r["desired"])/r["potential"] for r in macro]
    lag = [headroom[0],*headroom[:-1]]
    fractions = [1.-config["contestable_material_share"]*(1.-min(1.,h/config["full_access_headroom"]))
                 for h in lag]
    return lag,fractions


def integrated(source):
    source=one(
        source,'        self.funded = namespace["schedule_funded"]',
        '        from Resilience import funded_source\n'
        '        exec(funded_source(source[source.index("def schedule_funded"):source.index("\\n\\nOPT =")]),namespace)\n'
        '        self.funded = namespace["schedule_funded"]')
    source=one(source,'        fixed = physical_options["capital"]', '''        from Resilience import project_inputs
        b8=physical_options.get("b8")
        stock_based=bool(b8 and b8["stock_based_regime"])
        fixed = [dict(row, direct_core_multiplier=physical_options["multipliers"][i],
                      direct_price_shock_pp=physical_options["inflation"][i]*100.)
                 for i,row in enumerate(physical_options["capital"])]''')
    source=one(source,'                    cap = self.frame(mode, bg[j]["nominal_gdp_trn"] if lag else now["nominal_gdp_trn"], backlog[j])',
               '''                    remaining=options["capital"][j]["backlog_real_trn"] if stock_based else backlog[j]
                    cap = self.frame(mode, bg[j]["nominal_gdp_trn"] if lag else now["nominal_gdp_trn"], remaining)''')
    source=one(source,'            for iteration in range(1, self.frames["iterate_max"] + 1):',
               '''            iterate_max=b8["max_iterate"] if b8 else self.frames["iterate_max"]
            for iteration in range(1, iterate_max + 1):''')
    source=one(source,'if iteration == self.frames["iterate_max"] and mode["timing"] == "ITERATE":',
                     'if iteration == iterate_max and mode["timing"] == "ITERATE":')
    source=one(source,'                fit = self.funded(risk, self.capital, options, budget)', '''                if b8:
                    lag_headroom,material_access=project_inputs(current,policy,b8)
                    options=dict(options,b8_material_access=material_access)
                fit = self.funded(risk, self.capital, options, budget)''')
    source=one(source,'                    row.update(damage_tw_real_trn=fixed[i]["damage_tw_real_trn"],',
                      '''                    row.update(direct_core_multiplier=fixed[i]["direct_core_multiplier"],
                               direct_price_shock_pp=fixed[i]["direct_price_shock_pp"],
                               regime_prior_backlog=(fit[max(0,i-1)]["backlog_real_trn"] if stock_based else backlog[max(0,i-1)]),
                               fixed_prior_backlog=backlog[max(0,i-1)],
                               prior_supply_headroom_proxy=lag_headroom[i] if b8 else None,
                               damage_tw_real_trn=fixed[i]["damage_tw_real_trn"],''')
    source=one(source,'                    acct = self.accounts(current, policy, mode, backlog)',
                     '''                    acct = self.accounts(current,policy,mode,[r["backlog_real_trn"] for r in fit] if stock_based else backlog)
                if unchanged and stock_based:
                    acct = self.accounts(current,policy,mode,[r["backlog_real_trn"] for r in fit])''')
    source=one(source,'                effective = [min(r["need_work"], r["physical_limit"], n/d/(p["cost_per_repair"]*p["public_share"]))',
              '''                updated_access=project_inputs(current,policy,b8)[1] if b8 else [1.]*len(fit)
                effective = [min(r["need_work"], p["workforce_annual"], p["material_annual"]*a,
                                 n/d/(p["cost_per_repair"]*p["public_share"]))''')
    source=one(source,'                             for r, n, d in zip(fit, updated, updated_deflator)]',
                     '                             for r,n,d,a in zip(fit,updated,updated_deflator,updated_access,strict=True)]')
    source=one(source,'final_iteration_numerical_allowance_real_trn=reserve)',
               'final_iteration_numerical_allowance_real_trn=reserve, convergence_work_residual=work_residual,'
               ' convergence_work_tolerance=1e-9, convergence_iteration_limit=iterate_max)')
    return source


def funded_source(source):
    source=one(source,'        phys = min(p["workforce_annual"], p["material_annual"])',
        '''        workforce = p["workforce_annual"]
        access = options.get("b8_material_access")
        materials = p["material_annual"] * (access[i] if access is not None else 1.)
        phys = min(workforce,materials)''')
    return one(source,'                         reconstruction_net_demand_real_trn=spend - imports - displaced, physical_limit=phys, need_work=need_work,',
       '''                         reconstruction_net_demand_real_trn=spend - imports - displaced, physical_limit=phys, need_work=need_work,
                         workforce_limit_b8=workforce, materials_limit_b8=materials,
                         material_access=materials/p["material_annual"], repairs_tw_real_trn=alloc["tw"],
                         repairs_na_real_trn=alloc["na"], backlog_tw_real_trn=pending["tw"], backlog_na_real_trn=pending["na"],
                         depreciation_real_trn=dep, normal_capital_formation=normal, mobilization_pending_real_trn=sum(pending.values())+repaired-sum(eligible.values()),''')
