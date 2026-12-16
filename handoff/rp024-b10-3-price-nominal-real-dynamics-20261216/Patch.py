"""Bind the native income trace to the existing fiscal and export entry points."""


def one(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Ambiguous fixed runner anchor: {old}")
    return source.replace(old,new)


def integrated(source):
    source=one(source,
        "                        entries = apply_policy(rt, amounts, scope, year, c)",
        """                        from Income import book_common
                        state=income_paths.get((policy,year)) if c==condition else None
                        amounts=book_common(amounts,scope,state)
                        entries = apply_policy(rt, amounts, scope, year, c)
                        if state is not None and state["dynamic_contributions"]:
                            booked[policy,year,scope]=sum(e.amount for e in entries
                                if e.category=="social_contributions" and e.side=="in")""")
    source=one(source, '            exec(self.fiscal_code, ns)', '''            income_paths={}
            booked={}
            use_b5=options.get("b4_inputs",{}).get("b5")
            if use_b5:
                for i in range(30):
                    for policy, state in (
                        ("SQ",sq[i]["b5_state"]),
                        ("F",f[i]["b5_state"]),
                        ("N3",n3[i]["b5_income"]),
                    ):
                        income_paths[policy,2026+i]=dict(state,dynamic_contributions=use_b5["dynamic_contributions"])
            ns.update(income_paths=income_paths,booked=booked,condition=condition)
            exec(self.fiscal_code, ns)''')
    source=one(source, '                series = {"SQ": sq, "F": f, "N3": n3}[policy]', '''                for record in gfs[policy]:
                    year=int(record["year"])
                    scope=record["scope"]
                    if (policy,year,scope) in booked:
                        record["social_contributions"]=booked[policy,year,scope]
                    if scope=="GENERAL_GOVERNMENT" and use_b5 and use_b5["dynamic_contributions"]:
                        record["social_contributions"]=sum(booked[policy,year,s] for s in SCOPES[:3])
                series = {"SQ": sq, "F": f, "N3": n3}[policy]''')
    source = one(source, 'traces[policy].append(dict(year=r["year"],', '''traces[policy].append(dict(year=r["year"],
                         b5_income=income_paths.get((policy,r["year"])),
                         policy_price=dict(
                            vat_standard_rate=n3[i].get("VAT_standard_rate") if policy=="N3" else
                                (s["macro_row"] if policy=="SQ" else f_rows[i]).get("standard_tax_rate"),
                            vat_basket_index=f_rows[i].get("statutory_fixed_basket_index_2026_100") if policy=="F" else None,
                            education_trigger=f_rows[i].get("triggered") if policy=="F" else None,
                            education_trigger_assessed_growth=f_rows[i].get("trigger_assessed_growth") if policy=="F" else None,
                            gini_trigger=f_rows[i].get("gini_triggered") if policy=="F" else None,
                            migration_trigger=f_rows[i].get("trigger_migration") if policy=="F" else None,
                            circuit_halted=f_rows[i].get("circuit_halted") if policy=="F" else None),''')
    from Resilience import integrated as resilience
    return resilience(source)
