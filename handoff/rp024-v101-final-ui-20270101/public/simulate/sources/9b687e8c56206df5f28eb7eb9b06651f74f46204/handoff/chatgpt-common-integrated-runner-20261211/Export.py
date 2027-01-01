"""Export keyed results and validate scenario, physical, fiscal and attribution identities."""
import csv
import json
from Integrated import POLICIES, SCOPES, YEARS, close, csv_rows, packed

KEY = ("scenario", "condition", "path", "risk_case", "policy", "year")
PARTS = ("supply_side_core", "supply_absorbed", "demand_C", "demand_I", "demand_other")


def write_csv(path, rows):
    # Checkpoint JSON may be read from a different insertion order than a
    # fresh worker result. Keep the CSV schema canonical in either case.
    keys = set().union(*(r.keys() for r in rows))
    front = [k for k in (*KEY, "scope", "cell") if k in keys]
    fields = front + sorted(keys.difference(front))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cells_for(trace, grid, policy):
    stats = grid["stats"]
    scale = trace["coreD"] / trace["anchor"] * trace["factor"]
    hh = trace["hh"]
    close(sum(r[3] for r in hh["cells"]) + hh["residue"], hh["raw"], "household cash")
    close(sum(r[3]*r[4] for r in hh["cells"]) + hh["residue"]*hh["flat_mpc"], hh["effective"], "MPC")
    for j, (cell, response) in enumerate(zip(grid["income_cells"], hh["cells"], strict=True)):
        vat, med, identified, cash, mpc = response
        if policy == "N3":
            native = trace["native"][j]
            if int(native["year"]) != trace["year"] or int(native["cell"]) != j:
                raise ValueError("N3 cell ordering")
            count, income = native["households"], native["income_yen"]
            tax, local, premium = (native[k] for k in ("c41_oldtax", "c41_localtax", "c41_premium"))
        else:
            q = cell["quintile"]
            count = trace["pop"] / stats["mean_household_size"] * cell["share"]
            income = cell["income_yen"] * scale * 1.04
            tax = stats["income_tax_mean_paid_yen"][q]*stats["income_tax_paid_per2000"][q]/2000*scale*count/1e12
            local = stats["local_tax_mean_paid_yen"][q]*stats["local_tax_paid_per2000"][q]/2000*scale*count/1e12
            premium = stats["observed_premium_total_yen"][q]*(stats["paid_per_2000"][q]-stats["amount_unknown_per_2000"][q])/2000*scale*1.04*count/1e12
        yield dict(cell=j, quintile=cell["quintile"]+1, households=count, income_yen=income,
                   income_real_yen=income/(trace["coreD"]/trace["anchor"]), net_cash_change_trn=cash,
                   disposable_cash_proxy_trn=count*income/1e12-tax-local-premium+cash,
                   vat_cash_proxy_trn=vat, medical_cash_proxy_trn=med, identified_cash_trn=identified, mpc=mpc)


def publish(model, config, results, output, stage):
    from Household import GRID
    annual, cells, accounts, c5, sources = [], [], [], [], []
    fixed_validation = {}
    for (label, condition, path, risk, mode), group in results:
        for policy in POLICIES:
            payload, fiscal, capital, rooms, iteration, converged = group[policy]
            if risk == "NONE":
                file = f"Annual_AC01_AC07_{condition}.csv"
                reference = {(r["policy"], int(r["year"])): r for r in csv_rows(model.blob("C43", file)) if r["path"] == path}
            rows = [r for r in payload["annual"] if r["policy"] == policy]
            bridge = [r for r in payload["c5"] if r["policy"] == policy]
            sq_own = payload["traces"].get("SQ")
            sq_actual = group["SQ"][0]["traces"]["SQ"]
            if sq_own is None:
                sq_own = payload["sq_anchor"]
            scenario = dict(scenario=label, condition=condition, path=path, risk_case=risk, policy=policy)
            for i, row in enumerate(rows):
                year = row["year"]
                key = dict(scenario, year=year)
                d = bridge[i]
                trace = payload["traces"][policy][i]
                central, gg = fiscal["CENTRAL"][i], fiscal["GENERAL_GOVERNMENT"][i]
                cap = capital[i]
                room = rooms[i]
                real, nominal = row["real_gdp_trn"], row["nominal_gdp_trn"]
                close(real, d["real_gdp_trn"], "C5 to GFS GDP")
                deflator = nominal/real
                public = cap["public_reconstruction_real_trn"] * deflator
                over = max(0., public-room) if room is not None else 0.
                if mode["timing"] == "ITERATE" and converged and over > 1e-9:
                    raise ValueError(("converged nominal funding cap", key, over))
                if cap["work_units"] > model.capital["workforce_annual"] or cap["work_units"] > model.capital["material_annual"]:
                    raise ValueError(("physical cap", key))
                if year == 2026 or risk in ("BACKGROUND", "NONE"):
                    close(public + cap["backlog_real_trn"], 0., "no damage")
                if risk == "NONE":
                    for field in ("real_gdp_trn","nominal_gdp_trn","consumption_real_trn","investment_real_trn","pb","tax_revenue_trn"):
                        expected = float(reference[policy, year][field])
                        close(row[field], expected, "fixed C4.3 "+field, 1e-8)
                        fixed_validation[field] = max(fixed_validation.get(field, 0.), abs(row[field]-expected))
                step = {**row, **key, **cap}
                for k in ("conditional_balance","conditional_debt","conditional_debt_pct_gdp","conditional_net_interest",
                          "conditional_net_issuance","conditional_uncovered_accrual_need","central_conditional_refunding"):
                    step["fixed_gfs_"+k] = step.pop(k)
                step.update(dict(implicit_gdp_deflator=deflator, resolution_iterations=iteration,
                    resolution_converged=converged, resource_room_nominal_trn=room, funding_over_nominal_trn=over,
                    public_reconstruction_nominal_trn=public, central_pb=central["pb"], gg_pb=gg["pb"],
                    central_need=central["need"], central_debt=central["debt_close"], central_assets=central["assets_close"],
                    central_net_debt=central["net_debt"], central_interest_paid=central["interest_paid"],
                    central_net_issuance=central["net_issuance"], central_uncovered_need=central["uncovered_need"],
                    gg_conditional_debt=gg["debt_close"], gg_conditional_assets=gg["assets_close"],
                    actual_debt=None, gross_issuance=None, refinancing=None,
                    supply_potential_real_trn=d["potential"], desired_real_trn=d["desired"], unmet_demand_real_trn=d["unmet"],
                    supply_headroom_real_trn=d["headroom"], c43_cash_unallocated=trace["hh"]["residue"],
                    c43_cash_weighted=trace["hh"]["effective"], capital_policy_stock_real_trn=trace["capital_policy_stock"],
                    vat_added_target_nominal_trn=mode["vat"]*max(0.,next((float(r["business_benefit_not_traced"])
                       for r in model.vat if r["path"] == f"{condition}_{path}" and int(r["year"]) == year), 0.)) if policy == "F" and i else 0.))
                step["vat_added_target_real_trn"] = step["vat_added_target_nominal_trn"] / trace["coreD"]
                annual.append(step)
                for scope in SCOPES:
                    accounts.append(dict(key, **{k:v for k,v in fiscal[scope][i].items() if k != "year"}))
                cells.extend(dict(key, **r) for r in cells_for(trace, GRID, policy))
                sources.append(dict(key, **trace["hh"]["sources"]))
                own, actual = sq_own[i], sq_actual[i]
                shift = [own["core"]-actual["core"],
                         mode["supply"].get("capacity_absorption", model.supply["capacity_absorption"])*(own["supply"]-actual["supply"]),
                         own["C"]-actual["C"], own["I"]-actual["I"]]
                sq_gdp = group["SQ"][0]["annual"][i]["real_gdp_trn"] if group["SQ"][0]["annual"][i]["policy"] == "SQ" else next(
                    r["real_gdp_trn"] for r in group["SQ"][0]["annual"] if r["policy"] == "SQ" and r["year"] == year)
                gap = real-sq_gdp
                parts = [d[k]+s for k,s in zip(PARTS[:4],shift,strict=True)]
                parts.append(gap-sum(parts))
                close(sum(parts), gap, "integrated C5 closure")
                c5.append(dict(d, **{k:v for k,v in key.items() if k not in d}) |
                          dict(zip(PARTS, parts)) | dict(total_vs_SQ=gap, supply_effect=sum(parts[:2]), demand_CI=sum(parts[2:4])))
    key_of = lambda r: tuple(r[n] for n in KEY)
    index = {key_of(r):r for r in annual}
    if len(index) != len(annual) or len(annual) != 90*len(results) or len(cells) != 29*len(annual):
        raise ValueError("Complete annual / cell keys required")
    target = 1080 if stage == "B" else 180
    if sum(r["scenario"] == "candidate" for r in annual) != target:
        raise ValueError("Candidate coverage")
    if len({(*key_of(r), r["cell"]) for r in cells}) != len(cells):
        raise ValueError("Duplicate household cell")
    m20 = csv_rows(model.blob("M20", "Candidate/engine/baselines/f-sq-n3-20261130/evidence/Replayed_Main_Annual.csv"))
    m20_keys = {(r["condition"],r["policy"],int(r["year"])):r for r in m20 if r.get("scope") == SCOPES[-1]}
    summary = []
    for row in annual:
        label, c, p, risk, policy, year = key_of(row)
        bg = index.get((label,c,p,"BACKGROUND",policy,year))
        sq = index[label,c,p,risk,"SQ",year]
        ref = m20_keys.get((c,policy,year))
        for name in ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb"):
            row[name+"_vs_background"] = row[name]-bg[name] if bg else None
            row[name+"_vs_sq"] = row[name]-sq[name]
            row[name+"_minus_m20_formal_reference"] = row[name]-float(ref[name]) if ref and ref.get(name) else None
        if year == 2055:
            seq = [index[label,c,p,risk,policy,y] for y in YEARS]
            shock = {"TAIWAN":2027,"NANKAI":2031,"COMPOUND":2031}.get(risk)
            summary.append(dict(**{k:row[k] for k in KEY[:-1]}, real_gdp_2055=row["real_gdp_trn"],
                cumulative_gdp_loss_vs_background=-sum(x["real_gdp_trn_vs_background"] or 0. for x in seq),
                debt_2055=row["central_debt"], backlog_2055=row["backlog_real_trn"],
                recovery_year=next((x["year"] for x in seq if shock and x["year"] >= shock and x["backlog_real_trn"] < 1e-9),None),
                funding_binding_years=sum(x.get("funding_binding",0) for x in seq),
                fiscal_uncovered_need=sum(x["central_uncovered_need"] for x in seq)))
    for name, records in (("Annual",annual), ("C5",c5), ("Fiscal",accounts), ("Cash_Sources",sources), ("Summary",summary)):
        for label in sorted({r["scenario"] for r in records}):
            write_csv(output / f"{name}_{label}.csv", [r for r in records if r["scenario"] == label])
    for scope in sorted({(r["scenario"],r["condition"],r["path"],r["risk_case"]) for r in cells}):
        if scope[0] in ("candidate","c43_replay"):
            write_csv(output / ("Cells_"+"_".join(scope)+".csv"),
                      [r for r in cells if tuple(r[k] for k in KEY[:4]) == scope])
    ui_fields = (*KEY, "real_gdp_trn", "nominal_gdp_trn", "consumption_real_trn", "investment_real_trn",
                 "tax_revenue_trn", "pb", "backlog_real_trn", "central_debt", "central_uncovered_need",
                 "unmet_demand_real_trn", "public_reconstruction_nominal_trn")
    write_csv(output / "UI.csv", [{k:r[k] for k in ui_fields} for r in annual])
    units = {k:"key" for k in KEY} | {k:"trillion yen, real" for k in ui_fields[6:] if "_real_" in k or k in
             ("real_gdp_trn","consumption_real_trn","investment_real_trn")} 
    (output/"UI_Dictionary.json").write_bytes(packed(dict(keys=KEY, missing="empty field (N/A)",
         m20_comparison="same metric/condition/policy/year, official M20 path differs", units={
             k:units.get(k,"trillion yen, nominal") for k in ui_fields}, scenarios={label:mode for (label,_,_,_,mode),_ in results})))
    (output/"Dependencies.json").write_bytes(packed(model.inputs))
    unresolved = [key_of(r) for r in annual if not r["resolution_converged"]]
    breaches = [{**{k:r[k] for k in KEY}, "nominal_over":r["funding_over_nominal_trn"]} 
                for r in annual if r["funding_over_nominal_trn"] > 1e-9]
    (output/"Validation.json").write_text(json.dumps(dict(stage=stage, annual_rows=len(annual),
        candidate_rows=target, fiscal_rows=len(accounts), c5_rows=len(c5), c43_fixed_max_abs=fixed_validation,
        cells_checked=len(cells), nonconverged_keys=unresolved, nominal_over=breaches),indent=2)+"\n")
