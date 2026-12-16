"""Limited central recovery tranche woven into the fixed B10-3 solver."""


def draw_limit(year, issued, rules):
    if rules["first_issue_year"] <= year <= rules["last_issue_year"]:
        return min(rules["annual_cap_nominal_trn"],
                   max(0., rules["total_cap_nominal_trn"] - issued))
    return 0.


def funded_patch(source, replace):
    source = replace(source, "    rows = []", "    rows = []\n    issued = 0.\n    rules = options.get('b104_rules')")
    source = replace(source, "        work = min(need_work, phys, fund_limit)", """        ordinary = fund_limit
        if rules:
            price = options["b104_prices"][i]
            nominal_room = options["b104_ordinary_rooms"][i]
            limit = draw_limit(y, issued, rules)
            request = min(need_work, phys) * p["cost_per_repair"] * p["public_share"] * price
            fund_limit += limit / (price * p["cost_per_repair"] * p["public_share"])
        work = min(need_work, phys, fund_limit)
        if rules:
            used = work * p["cost_per_repair"] * p["public_share"] * price
            extra = min(limit, max(0., used - nominal_room))
            issued += extra""")
    source = replace(source, "        assert stock >= 0 and service >= 0", """        if rules:
            rows[-1].update(recovery_request_nominal=request, supplemental_cap=limit,
                           supplemental_issue=extra, supplemental_stock=issued,
                           ordinary_funding_limit_work=ordinary, recovery_trial_price=price)
        assert stock >= 0 and service >= 0""")
    return source


def integrated(source, replace):
    source = replace(source, '        self.funded = namespace["schedule_funded"]', '''        from Finance import funded_patch, draw_limit
        from Resilience import funded_source
        namespace["draw_limit"] = draw_limit
        exec(funded_patch(funded_source(source[source.index("def schedule_funded"):source.index("\\n\\nOPT =")]), one_b104), namespace)
        self.funded = namespace["schedule_funded"]''')
    source = "from Patch import one as one_b104\n" + source
    source = replace(source, "def accounts(self, payload, policy, mode, reference_backlog):",
                     "def accounts(self, payload, policy, mode, reference_backlog, recovery=None):")
    source = replace(source, '            scope_rows = []', '            scope_rows = []\n            tranche = 0.')
    source = replace(source, '                balance = get("conditional_balance")', '''                balance = get("conditional_balance")
                extra = recovery[i].get("supplemental_issue", 0.) if scope == "CENTRAL" and recovery else 0.
                tranche_open = tranche
                tranche += extra''')
    source = replace(source, 'self.simulate([year], [balance]', 'self.simulate([year], [balance+extra]')
    source = replace(source, '                paid, received =', '''                if extra:
                    step["balance"] -= extra
                    for name in ("net_issuance", "net_financing", "net_debt", "debt_close"):
                        step[name] += extra
                step.update(supplemental_issue=extra, supplemental_open=tranche_open,
                            supplemental_close=tranche, supplemental_interest=(r+shift)*tranche_open,
                            effective_interest_rate=r+shift, ordinary_issuance=step["net_issuance"]-extra)
                paid, received =''')
    source = replace(source, '("debt_open", "debt_close", "assets_open", "assets_close", "net_issuance", "net_redemption",',
        '("supplemental_issue", "supplemental_open", "supplemental_close", "supplemental_interest", "ordinary_issuance",\n                    "debt_open", "debt_close", "assets_open", "assets_close", "net_issuance", "net_redemption",')
    source = replace(source, '                values, deflators = [], []', '                values, deflators, traces = [], [], []')
    source = replace(source, '                    values.append(max(0., cap-bg_central[j]["need"]-drag))',
        '''                    raw = cap-bg_central[j]["need"]-drag
                    values.append(max(0.,raw))
                    traces.append(dict(ordinary_room_nominal=max(0.,raw), ordinary_room_unfloored=raw,
                                      room_frame=cap, background_need=bg_central[j]["need"],
                                      crisis_drag=drag, non_recovery_need=demand))''')
    source = replace(source, '                return values, deflators', '                return values, deflators, traces')
    source = replace(source, '                room, deflator = rooms(current, acct)',
                     '                room, deflator, _ = rooms(current, acct)')
    source = replace(source, '                fit = self.funded(risk, self.capital, options, budget)', '''                rules = mode.get("b104_rules")
                if rules:
                    options = dict(options, b104_rules=rules, b104_prices=deflator, b104_ordinary_rooms=room)
                fit = self.funded(risk, self.capital, options, budget)''')
    source = replace(source, 'self.accounts(current,policy,mode,[r["backlog_real_trn"] for r in fit] if stock_based else backlog)',
        'self.accounts(current,policy,mode,[r["backlog_real_trn"] for r in fit] if stock_based else backlog,fit)')
    source = replace(source, 'self.accounts(current,policy,mode,[r["backlog_real_trn"] for r in fit])',
        'self.accounts(current,policy,mode,[r["backlog_real_trn"] for r in fit],fit)')
    source = replace(source, '                updated, updated_deflator = rooms(current, acct)',
                     '                updated, updated_deflator, room_trace = rooms(current, acct)')
    source = replace(source, '                work_residual = max(abs(a-r["work_units"]) for a,r in zip(effective,fit,strict=True))',
        '''                if rules:
                    trial = self.funded(risk,self.capital,dict(options,b104_prices=updated_deflator,
                        b104_ordinary_rooms=updated,b8_material_access=updated_access),
                        [n/d for n,d in zip(updated,updated_deflator,strict=True)])
                    effective = [r["work_units"] for r in trial]
                    issue_residual = max(abs(a["supplemental_issue"]-b["supplemental_issue"])
                                         for a,b in zip(fit,trial,strict=True))
                    updated = [n+r["supplemental_cap"] for n,r in zip(updated,trial,strict=True)]
                else:
                    issue_residual = 0.
                work_residual = max(abs(a-r["work_units"]) for a,r in zip(effective,fit,strict=True))''')
    source = replace(source, '                last_ledger = fit',
        '''                converged = converged and issue_residual < 1e-9
                last_ledger = [dict(r, **trace, supplemental_issue_residual=issue_residual)
                               for r,trace in zip(fit,room_trace,strict=True)]''')
    return source
