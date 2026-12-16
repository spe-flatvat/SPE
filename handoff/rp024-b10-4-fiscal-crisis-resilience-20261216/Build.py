"""Validate native runs and build the handoff tables."""
import argparse
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
KEY = ("condition", "path", "risk_case", "policy", "year")
SCOPES = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT")
GDP = "real_gdp_trn"
PRICE = "implicit_gdp_deflator"
FIELDS = (GDP, "nominal_gdp_trn", PRICE, "desired_real_trn", "supply_potential_real_trn",
          "household_real_resources", "tax_revenue_trn", "gg_pb", "central_debt",
          "central_uncovered_need", "backlog_real_trn", "social_contributions")
RECOVERY = """resource_room_nominal_trn ordinary_room_nominal ordinary_room_unfloored room_frame
background_need crisis_drag non_recovery_need public_reconstruction_nominal_trn recovery_request_nominal
supplemental_issue supplemental_stock supplemental_cap recovery_trial_price
need_work work_units workforce_limit_b8 materials_limit_b8 physical_limit funding_limit_work
ordinary_funding_limit_work backlog_open_real_trn damage_tw_real_trn damage_na_real_trn
repairs_real_trn imported_real_trn displaced_real_trn reconstruction_net_demand_real_trn
public_reconstruction_real_trn private_reconstruction_real_trn direct_core_multiplier direct_price_shock_pp
resolution_converged resolution_iterations convergence_work_residual supplemental_issue_residual funding_over_nominal_trn""".split()
CAPITAL = """capital_open capital_close formation depreciation extra_disposal repair damage capacity desired
ordinary_funding_cap labor technology available_orders delivery_ratio""".split()
FISCAL = """pb primary_revenue primary_expenditure tax interest_paid interest_received effective_interest_rate
debt_open debt_close net_issuance net_financing ordinary_issuance net_redemption frame_cap_nominal
assets_open assets_close asset_drawdown asset_acquisition balance unallocated_cash uncovered_need need
supplemental_open supplemental_close supplemental_issue supplemental_interest""".split()
PINS = {
    "B9": ("9ce5e961a153a96f6ee30fc6cec694d63d44e377", "rp024-b9-integrated-full-series-20261216"),
    "B101": ("64b57d0b6da07fcd6214ba444a79113ff0b46e9d", "rp024-b10-1-growth-capital-model-20261216"),
    "B102": ("d3bf12ba23c51f0e5da55966b3f31060e776f018", "rp024-b10-2-demand-supply-dynamics-20261216"),
    "B103": ("2d4a70abcfcff916b1980c7176d4e1358d06f061", "rp024-b10-3-price-nominal-real-dynamics-20261216"),
}
TOL = 2e-7


def rows(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def index(records, keys=KEY):
    result = {tuple(r[n] for n in keys): r for r in records}
    assert len(result) == len(records)
    return result


def write(path, records):
    names = list(dict.fromkeys(n for r in records for n in r))
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, names, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def num(r, k):
    return float(r[k]) if r.get(k) not in (None, "", "N/A") else 0.


def near(a, b, context, tol=TOL):
    assert abs(a-b) <= tol, (context, a, b)


def persistent(seq, pred):
    return next((r["year"] for i, r in enumerate(seq) if len(seq[i:i+3]) == 3
                 and all(pred(q) for q in seq[i:i+3])), None)


def read_basis(args):
    refs = {}
    path = "handoff/" + PINS["B103"][1]
    for name in ("Annual_B103.csv", "Sensitivity_P0.csv", "Sensitivity_P1.csv", "Sensitivity_P3.csv", "Comparison_Annual.csv"):
        data = ((args.fixed_copy / name).read_bytes() if args.fixed_copy else
                subprocess.check_output(["git", "-C", str(args.repo), "cat-file", "blob",
                                         f'{PINS["B103"][0]}:{path}/{name}']))
        refs[name] = list(csv.DictReader(io.StringIO(data.decode())))
    return refs


def validate_mode(mode, annual, fiscal, settings):
    assert len(annual) == (270 if mode in ("ON", "OFF") else 90)
    assert len(fiscal) == 4 * len(annual)
    bad = set()
    maximum = defaultdict(float)
    for k, r in sorted(annual.items()):
        g = lambda n: num(r, n)
        c = fiscal[(*k, "CENTRAL")]
        f = lambda n: num(c, n)
        prev = (*k[:-1], str(int(k[-1])-1))
        near(g("nominal_gdp_trn"), g(GDP)*g(PRICE), (mode,k,"nominal"))
        near(g(GDP), min(g("desired_real_trn"),g("supply_potential_real_trn")), (mode,k,"allocation"))
        near(g("central_debt"), f("debt_close"), (mode,k,"central"))
        near(g("central_interest_paid"), f("interest_paid"), (mode,k,"interest"))
        near(g("supplemental_issue"), f("supplemental_issue"), (mode,k,"issue"))
        near(f("supplemental_close"), f("supplemental_open")+f("supplemental_issue"), (mode,k,"tranche"))
        near(f("supplemental_interest"), f("effective_interest_rate")*f("supplemental_open"), (mode,k,"tranche interest"))
        near(f("interest_paid"), f("effective_interest_rate")*f("debt_open"), (mode,k,"total interest"))
        near(f("net_issuance"), f("ordinary_issuance")+f("supplemental_issue"), (mode,k,"split"))
        assert f("ordinary_issuance") <= f("frame_cap_nominal")+TOL, (mode,k,"ordinary cap")
        scale = settings["multipliers"][mode]
        assert -TOL <= f("supplemental_issue") <= scale*settings["annual_cap_nominal_trn"]+TOL
        assert f("supplemental_close") <= scale*settings["total_cap_nominal_trn"]+TOL
        for scope in SCOPES:
            a = fiscal[(*k,scope)]
            v = lambda n: num(a,n)
            near(v("debt_close"), v("debt_open")+v("net_financing"), (mode,k,scope,"debt"))
            near(v("assets_close"),v("assets_open")+v("asset_acquisition")-v("asset_drawdown"),(mode,k,scope,"assets"))
            near(v("unallocated_cash"), v("balance")+v("net_financing")+v("asset_drawdown")-v("asset_acquisition"),
                 (mode,k,scope,"cash"))
            if prev in annual:
                near(v("debt_open"), num(fiscal[(*prev,scope)],"debt_close"),(mode,k,scope,"debt continuity"))
        for col in ("debt_close","balance","interest_paid","net_financing","supplemental_issue"):
            near(num(fiscal[(*k,SCOPES[-1])],col),sum(num(fiscal[(*k,s)],col) for s in SCOPES[:3]),(mode,k,col,"sectors"))
        if int(k[-1]) == 2026:
            near(g(GDP), 580., (mode,k,"real anchor"))
            near(g("nominal_gdp_trn"), 600., (mode,k,"nominal anchor"))
        active = scale and k[2] == "COMPOUND" and settings["first_issue_year"] <= int(k[-1]) <= settings["last_issue_year"]
        if not active:
            near(g("supplemental_issue"), 0., (mode,k,"issue boundary"))
        near(g("backlog_real_trn"),g("backlog_open_real_trn")+g("damage_tw_real_trn")+
             g("damage_na_real_trn")-g("repairs_real_trn"),(mode,k,"backlog"))
        b = lambda n: g("b5_b10_"+n)
        near(b("capital_close"), b("capital_open")-b("depreciation")-b("damage")-
             g("b5_b102_extra_disposal")+b("repair")+b("formation"),(mode,k,"capital"))
        near(b("repair"),g("repairs_real_trn"),(mode,k,"repair booked once"))
        if k[2] == "COMPOUND":
            near(g("work_units"), min(g("need_work"), g("physical_limit"), g("funding_limit_work")), (mode,k,"work"))
            near(g("physical_limit"),min(g("workforce_limit_b8"),g("materials_limit_b8")),(mode,k,"physical"))
            near(g("ordinary_room_nominal"),max(0.,g("room_frame")-g("background_need")-g("crisis_drag")),(mode,k,"room"))
            if r["resolution_converged"] == "True":
                near(g("supplemental_issue"),max(0.,g("public_reconstruction_nominal_trn")-g("ordinary_room_nominal")),
                     (mode,k,"dedicated source/use"))
            if g("supplemental_issue") > TOL:
                assert g("work_units") > 0 and g("supplemental_issue") <= g("recovery_request_nominal")+TOL
        for n in ("convergence_work_residual","supplemental_issue_residual","funding_over_nominal_trn"):
            maximum[n] = max(maximum[n],g(n))
        if r["resolution_converged"] != "True":
            bad.add(k[:-1])
    return dict(rows=len(annual), unconverged=sorted(bad), **maximum)


def compare_exact(observed, fixed):
    maximum = 0.
    count = 0
    for k, old in fixed.items():
        for col, value in old.items():
            row = observed[k]
            reported = {
                "central_interest_nominal": "central_interest_paid",
                "restoration_funding_room_nominal": "resource_room_nominal_trn",
                "restoration_workforce_limit": "workforce_limit_b8",
                "restoration_material_limit": "materials_limit_b8",
                "restoration_funding_limit": "funding_limit_work",
                "restoration_work": "work_units",
                "restoration_backlog_open": "backlog_open_real_trn",
                "repair_real": "repairs_real_trn",
                "damage_tw": "damage_tw_real_trn",
                "damage_na": "damage_na_real_trn",
                "productive_formation": "b5_b10_formation",
                "productive_unfilled": "b5_b10_investment_unfilled",
                "operating_proxy": "b5_b102_operating_proxy",
            }
            now = row.get(reported.get(col, col))
            if now is None:
                now = row.get("b5_b7_"+col, row.get("b5_b10_"+col))
            if now is None or col in KEY or col == "mode" or value in ("", "N/A"):
                continue
            try:
                delta = abs(float(value)-float(now))
            except ValueError:
                assert value == str(now), (k,col,value,now)
            else:
                maximum = max(maximum,delta)
                count += 1
                near(delta,0.,(k,col,"OFF"))
    return dict(numeric_cells=count,max_absolute_difference=maximum)


def main(args):
    config = json.loads((HERE/"Settings.json").read_text())
    refs = read_basis(args)
    modes, full, tables = {}, {}, {}
    for mode in config["multipliers"]:
        root = args.runs/mode
        ann = index([r for r in rows(root/"Annual_BASE.csv") if r["scenario"] == "BASE"])
        fisc = index([r for r in rows(root/"Fiscal_BASE.csv") if r["scenario"] == "BASE"], (*KEY,"scope"))
        for r in ann.values():
            r["household_real_resources"] = num(r,"household_resource_nominal_trn")/num(r,PRICE)
        modes[mode] = validate_mode(mode,ann,fisc,config)
        full[mode], tables[mode] = ann,fisc

    off = compare_exact(full["OFF"],index(refs["Annual_B103.csv"]))
    off3 = compare_exact(full["P3OFF"],{k:r for k,r in index(refs["Sensitivity_P3.csv"]).items() if k[2]=="COMPOUND"})
    for mode, run in full.items():
        control = full["P3OFF"] if mode.startswith("P3") else full["OFF"]
        for k, r in run.items():
            base = control[k]
            for col in ("direct_core_multiplier","direct_price_shock_pp",
                        "b5_b10_technology","damage_tw_real_trn"):
                near(num(r,col),num(base,col),(mode,k,col,"fixed condition"))
            if k[3] == "N3":
                near(num(r,"policy_vat_standard_rate"),num(base,"policy_vat_standard_rate"),
                     (mode,k,"N3 fixed VAT"))
            if k[2] == "BACKGROUND":
                for col in FIELDS:
                    near(num(r,col),num(base,col),(mode,k,col,"unchanged background"))
    old_comparison = index(refs["Comparison_Annual.csv"])
    background3 = index([r for r in refs["Sensitivity_P3.csv"] if r["risk_case"] == "BACKGROUND"])
    assert old_comparison
    outputs = defaultdict(list)
    groups = defaultdict(list)
    output = args.output
    for mode, run in full.items():
        ctrl = full["P3OFF"] if mode.startswith("P3") else full["OFF"]
        for k,r in sorted(run.items()):
            c,p,risk,policy,y = k
            background = background3 if mode.startswith("P3") else full["OFF"]
            base = background[(c,p,"BACKGROUND",policy,y)]
            sq = background[(c,p,"BACKGROUND","SQ",y)]
            prior = ctrl[k]
            record = dict(zip(KEY,k), mode=mode)
            central = tables[mode][(*k,"CENTRAL")]
            metrics = {n:num(r,n) for n in FIELDS}
            fiscal_extra = {n:num(central,n) for n in ("supplemental_interest","supplemental_close")}
            price = num(r,PRICE)
            annual = dict(record, **metrics, **fiscal_extra, central_debt_real=metrics["central_debt"]/price,
                          debt_to_gdp=metrics["central_debt"]/metrics["nominal_gdp_trn"],
                          central_uncovered_real=metrics["central_uncovered_need"]/price,
                          external_price_reference=num(r,"b5_b7_external_reference"),
                          realized_log_inflation=num(r,"b5_b7_log_inflation"))
            annual.update({n:r.get(n) for n in ("resolution_converged","resolution_iterations","convergence_work_residual")})
            outputs["Annual_B104.csv" if mode=="ON" else "Annual_Controls_Sensitivity.csv"].append(annual)
            ledger = dict(record, **{n:r.get(n) for n in RECOVERY},
                          central_interest_paid=num(central,"interest_paid"),
                          central_primary_expenditure=num(central,"primary_expenditure"),
                          central_primary_revenue=num(central,"primary_revenue"),
                          central_balance=num(central,"balance"), central_tax=num(central,"tax"),
                          ordinary_issuance=num(central,"ordinary_issuance"), recovery_price=price)
            outputs["Funding_Recovery.csv"].append(ledger)
            outputs["Capital.csv"].append(dict(record, **{n:num(r,"b5_b10_"+n) for n in CAPITAL}))
            for scope in SCOPES:
                a = tables[mode][(*k,scope)]
                outputs[f"Fiscal_{mode}.csv"].append(dict(record,scope=scope,**{n:a.get(n) for n in FISCAL}))
            delta = dict(record)
            for n,v in metrics.items():
                delta[n+"_vs_own_background"] = v-num(base,n)
                delta[n+"_vs_sq_background"] = v-num(sq,n)
                delta[n+"_vs_same_price_off"] = v-num(prior,n)
            for model in ("B9","B101","B102","B103"):
                old = old_comparison[k]
                for n,v in metrics.items():
                    col = model.lower()+"_"+n
                    if mode == "ON":
                        delta[n+"_vs_"+model] = v-num(old,col) if old.get(col) else None
            outputs["Comparison.csv"].append(delta)
            groups[(mode,*k[:-1])].append((annual,ledger,delta,base))
    for group, data in groups.items():
        mode,c,p,risk,policy = group
        end, last, diff, _ = data[-1]
        after = [dict(a, gdp_ratio=a[GDP]/num(b,GDP), hh_ratio=a["household_real_resources"]/num(b,"household_real_resources"),
                      uncovered_delta=a["central_uncovered_need"]-num(b,"central_uncovered_need"),
                      pb_ratio=(a["gg_pb"]-num(b,"gg_pb"))/num(b,"nominal_gdp_trn"))
                 for a,_,_,b in data if risk=="COMPOUND" and int(a["year"])>2031]
        gaps = [d[GDP+"_vs_own_background"] for _,_,d,_ in data if d[GDP+"_vs_own_background"] is not None]
        outputs["Series_Summary.csv"].append(dict(mode=mode,condition=c,path=p,risk_case=risk,policy=policy,
            gdp2055=end[GDP],gdp2055_vs_off=diff[GDP+"_vs_same_price_off"],
            household2055_vs_off=diff["household_real_resources_vs_same_price_off"],
            cumulative_gdp_vs_off=sum(d[GDP+"_vs_same_price_off"] for _,_,d,_ in data),
            cumulative_tax_vs_off=sum(d["tax_revenue_trn_vs_same_price_off"] for _,_,d,_ in data),
            cumulative_public_recovery_cost=sum(num(l,"public_reconstruction_nominal_trn") for _,l,_,_ in data),
            cumulative_supplemental_issue=sum(num(l,"supplemental_issue") for _,l,_,_ in data),
            cumulative_supplemental_interest=sum(a["supplemental_interest"] for a,_,_,_ in data),
            debt2055=end["central_debt"], debt2055_vs_off=diff["central_debt_vs_same_price_off"],
            debt_ratio2055=end["debt_to_gdp"],uncovered2055=end["central_uncovered_need"],
            backlog2055=end["backlog_real_trn"],
            signed_cumulative_crisis_gap=sum(gaps) if gaps else None,
            cumulative_crisis_losses_only=sum(max(0.,-g) for g in gaps) if gaps else None,
            physical_clear_year=next((a["year"] for a,_,_,_ in data if risk=="COMPOUND" and int(a["year"])>2031
                                      and a["backlog_real_trn"]<1e-9),None),
            gdp_recovery_year=persistent(after,lambda a:a["gdp_ratio"]>=.99),
            household_recovery_year=persistent(after,lambda a:a["hh_ratio"]>=.99),
            fiscal_recovery_year=persistent(after,lambda a:a["uncovered_delta"]<=.01 and a["pb_ratio"]>=-.01)))
    for ref, source in ((0,"Sensitivity_P0.csv"),(1,"Sensitivity_P1.csv"),
                        (2,"Annual_B103.csv"),(3,"Sensitivity_P3.csv")):
        for r in refs[source]:
            if (r["path"],r["risk_case"],r["year"]) == ("NEGATIVE_M05","COMPOUND","2055"):
                outputs["Price_Comparison.csv"].append(dict(reference_pct=ref,policy=r["policy"],
                    mode="B103_FIXED",gdp2055=num(r,GDP),backlog2055=num(r,"backlog_real_trn"),
                    debt_to_gdp=num(r,"central_debt")/num(r,"nominal_gdp_trn")))
    for group,data in groups.items():
        mode,c,p,risk,policy = group
        if (p,risk) == ("NEGATIVE_M05","COMPOUND") and mode in ("ON","P3"):
            end,*_ = data[-1]
            outputs["Price_Comparison.csv"].append(dict(reference_pct=3 if mode=="P3" else 2,
                policy=policy,mode=mode,gdp2055=end[GDP],backlog2055=end["backlog_real_trn"],
                debt_to_gdp=end["debt_to_gdp"]))
    for filename, records in outputs.items():
        write(output/filename,records)
    for mode in modes:
        lines = (args.runs/f"{mode}.log").read_text().splitlines()
        (output/f"Execution_{mode}.log").write_text("\n".join(line for line in lines if not line.startswith("Updating files:"))+"\n")
    (output/"Validation.json").write_text(json.dumps(dict(modes=modes,off=off,off3=off3),indent=2)+"\n")
    for mode in ("ON","P3"):
        name = "Native_Dependencies.json" if mode=="ON" else "Price3_Dependencies.json"
        (output/name).write_bytes((args.runs/mode/"Dependencies.json").read_bytes())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","runs","output","fixed-copy"):
        cli.add_argument("--"+arg,type=Path,required=arg!="fixed-copy")
    main(cli.parse_args())
