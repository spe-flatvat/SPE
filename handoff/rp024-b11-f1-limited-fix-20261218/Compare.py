"""Verify and package the eight corrected N3 series using the pinned B11-4 analyzer."""
import argparse
import json
from pathlib import Path
import sys

MODES = ("B113_uniform", "B113_reallocation")
RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
ROUTE = "A_NEGATIVE_M05"
EVENT = {"TAIWAN": 2027, "NANKAI": 2031, "COMPOUND": 2031}
GDP = "real_gdp_trn"
METRICS = {
    "Annual": (GDP, "nominal_gdp_trn", "implicit_gdp_deflator", "desired_real_trn",
               "supply_potential_real_trn", "consumption_real_trn", "investment_real_trn",
               "household_real_resources", "gg_pb", "central_debt", "central_interest_paid",
               "central_uncovered_need", "backlog_real_trn", "work_units"),
    "Investment": ("legacy_demand_core", "labor_index", "ordinary_finance", "before_price_funding_cap",
                   "ordinary_authorized", "formation", "capital_open", "capital_close", "depreciation",
                   "repair", "damage"),
}
CRISIS = (GDP, "central_uncovered_need", "gg_pb", "household_real_resources")


def series(rows, policy):
    selected = sorted((row for row in rows if row["policy"] == policy), key=lambda row: int(row["year"]))
    assert [int(row["year"]) for row in selected] == list(range(2026, 2056)), policy
    return selected


def recovery(rows, peace, risk):
    if risk not in EVENT:
        return dict(physical=None, gdp=None, household=None, fiscal=None)
    pairs = [(r, p) for r, p in zip(rows, peace, strict=True) if int(r["year"]) > EVENT[risk]]

    def streak(predicate):
        return next((int(pairs[i][0]["year"]) for i in range(len(pairs)-2)
                     if all(predicate(r, p) for r, p in pairs[i:i+3])), None)

    return dict(
        physical=next((int(r["year"]) for r, _ in pairs if float(r["backlog_real_trn"]) < 1e-9), None),
        gdp=streak(lambda r, p: float(r[GDP]) >= .99*float(p[GDP])),
        household=streak(lambda r, p: float(r["household_real_resources"]) >= .99*float(p["household_real_resources"])),
        fiscal=streak(lambda r, p: float(r["central_uncovered_need"])-float(p["central_uncovered_need"]) <= .01
                      and float(r["gg_pb"])-float(p["gg_pb"]) >= -.01*float(p["nominal_gdp_trn"])),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("engine", "work", "cache", "fixed", "diagnosis", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--mode", choices=MODES, action="append")
    args = parser.parse_args()
    modes = tuple(dict.fromkeys(args.mode or MODES))
    sys.path.insert(0, str(args.engine.resolve()))
    from Analyze import Checks, read, run, write
    from Fetch import pinned

    work, out = args.work, args.out
    (work / "Jobs.json").write_text(json.dumps({f"{mode}__{ROUTE}": RISKS for mode in modes}, indent=2) + "\n")
    checked = work / "checked"
    run(work, args.cache, checked)
    checks = Checks()
    old_f1 = {(r["mode"], r["risk"], int(r["year"])): r
              for r in read(args.diagnosis / "F1_Trace.csv")}
    result, summary, support = [], [], []
    n_contaminated = 0
    vat_reference = {(r["risk_case"], int(r["year"])): float(r["vat_standard_rate"])
                     for r in read(pinned(args.cache, "b105", "Annual_A_NEGATIVE_M05_OFF.csv"))
                     if r["policy"] == "N3"}
    assert len(vat_reference) == 120

    def at(row, name):
        return float(row[name])

    for mode in modes:
        src = work / "native" / f"{mode}__{ROUTE}"
        native = read(src / "Annual_BASE.csv")
        annual_raw = [r for r in native if r["policy"] == "N3" and r["scenario"] == "BASE"]
        assert len(annual_raw) == 120
        write(out / f"Native_Annual_{mode}.csv", annual_raw)
        for name in ("Schedule.json", "Dependencies.json", "Validation.json"):
            (out / f"Native_{mode}_{name}").write_bytes((src / name).read_bytes())
        schedules = json.loads((args.fixed / "Native_Schedules.json").read_text())
        assert json.loads((src / "Schedule.json").read_text()) == schedules[f"{mode}__{ROUTE}"]
        prior_peace = series(read(args.fixed / "Annual" / f"{ROUTE}__{mode}__BACKGROUND.csv"), "N3")
        next_peace = series(read(checked / "Annual" / f"{mode}__{ROUTE}__BACKGROUND.csv"), "N3")
        for risk in RISKS:
            tag = f"{mode}__{ROUTE}__{risk}.csv"
            fixed_annual = read(args.fixed / "Annual" / f"{ROUTE}__{mode}__{risk}.csv")
            new_annual = read(checked / "Annual" / tag)
            new_invest = read(checked / "Investment" / tag)
            n3_annual = series(new_annual, "N3")
            n3_invest = series(new_invest, "N3")
            prior = {"Annual": series(fixed_annual, "N3"),
                     "Investment": series(read(args.fixed / "Investment" / tag), "N3")}
            after = {"Annual": n3_annual, "Investment": n3_invest}
            raws = series([r for r in annual_raw if r["risk_case"] == risk], "N3")
            sq = series(new_invest, "SQ")
            fixed_cases = [r for r in native if r["risk_case"] == risk and r["scenario"] == "BASE"]
            assert len(fixed_cases) == 90
            for policy in ("SQ", "F"):
                peaks = [abs(at(a, col)-at(b, col)) for a,b in zip(series(fixed_annual, policy), series(new_annual, policy), strict=True)
                         for col in (*METRICS["Annual"], "legacy_demand_core")]
                support.append(dict(mode=mode, risk=risk, policy=policy, compared_cells=len(peaks), max_abs=max(peaks)))
            for group in ("Investment", "Fiscal", "Allocation", "Recovery"):
                p = checked / group / tag
                if p.exists():
                    write(out / group / tag, (r for r in read(p) if r["policy"] == "N3"))
            current_weakness = [0.]
            for previous, current in zip(n3_annual, n3_annual[1:]):
                slack = max(0., 1.-at(current,GDP)/at(current,"supply_potential_real_trn"))
                sales = at(current,GDP)/at(previous,GDP)-1.
                orders = at(current,"desired_real_trn")/at(previous,"desired_real_trn")-1.
                current_weakness.append(min(slack,max(0.,-sales,-orders)))
            for i, (row, inv, raw) in enumerate(zip(n3_annual, n3_invest, raws, strict=True)):
                year = int(row["year"])
                ident = (mode, risk, str(year))
                observed_core = at(inv, "legacy_demand_core")
                baseline = old_f1[mode, risk, year]
                check = checks.add
                check("F1_fixed_SQ_legacy", observed_core, at(baseline, "sq_legacy"), ident)
                check("F1_native_SQ_legacy", observed_core, at(sq[i], "legacy_demand_core"), ident)
                n_contaminated += abs(at(baseline,"B11_minus_SQ")) > 1e-6
                expected = at(baseline, "n3_legacy_B11")
                check("F1_previous_core", at(prior["Investment"][i], "legacy_demand_core"), expected, ident)
                check("N3_exported_VAT_vs_fixed_B10", at(raw,"policy_vat_standard_rate"),
                      vat_reference[risk, year], ident)
                check("convergence", float(row["converged"] != "True"), 0., ident)
                g = 1.
                if i:
                    prev, prev_raw = n3_annual[i-1], raws[i-1]
                    g -= min(.01, .10*at(prev, "unmet_demand_real_trn")/at(prev, "desired_real_trn"))
                    margin = at(prev, GDP)-(at(prev_raw,"b5_wage_bill")+at(prev_raw,"b5_employer_contribution"))/at(prev_raw,"b5_native_core_deflator")
                    check("F2_prior_margin", at(inv, "preceding_operating_proxy"), margin, ident)
                denominator = at(baseline, "b11_b6_factor")
                old_weak = at(prior["Investment"][i], "prevailing_weakness")
                old_skill = 1.-min(.005, .1*old_weak)
                native_labor = at(prior["Investment"][i], "labor_index")/(denominator*old_skill)
                persistent = min(current_weakness[i-1], current_weakness[i-2]) if i >= 2 else 0.
                check("F3_persistent_weakness", at(inv,"prevailing_weakness"), persistent, ident)
                new_skill = 1.-min(.005, .1*persistent)
                check("F3_skill", at(raw,"b5_b10_skill_factor"), new_skill, ident)
                check("F3_labor", at(inv, "labor_index"), native_labor*g*new_skill, ident)
                line = dict(mode=mode,risk=risk,year=year,B6_factor=g,skill_factor=new_skill)
                for name, cols in METRICS.items():
                    for col in cols:
                        before, now = at(prior[name][i], col), at(after[name][i], col)
                        line.update({f"{col}_before":before,f"{col}_after":now,f"{col}_delta":now-before})
                for col in CRISIS:
                    line[f"{col}_own_gap_before"] = at(prior["Annual"][i],col)-at(prior_peace[i],col)
                    line[f"{col}_own_gap_after"] = at(row,col)-at(next_peace[i],col)
                    line[f"{col}_own_gap_delta"] = line[f"{col}_own_gap_after"]-line[f"{col}_own_gap_before"]
                result.append(line)
            lines = result[-30:]
            sums = dict(mode=mode, risk=risk,
                        cumulative_gdp_delta=sum(r[GDP+"_delta"] for r in lines),
                        cumulative_gdp_own_gap_before=sum(r[GDP+"_own_gap_before"] for r in lines),
                        cumulative_gdp_own_gap_after=sum(r[GDP+"_own_gap_after"] for r in lines))
            sums.update({key+"_2055":value for key,value in lines[-1].items() if key.endswith(("_before","_after","_delta"))})
            for label, table, peace in (("before",prior["Annual"],prior_peace),("after",n3_annual,next_peace)):
                sums.update({f"{key}_recovery_{label}":y for key,y in recovery(table,peace,risk).items()})
            summary.append(sums)
    assert len(result) == 120*len(modes) and n_contaminated == 43*len(modes)
    write(out / "Comparison.csv", result)
    write(out / "Summary.csv", summary)
    write(out / "Support_Comparison.csv", support)
    write(out / "Checks_F1_F2_F3.csv", checks.cases.values())
    validation = dict(series=4*len(modes), years=len(result), previously_contaminated=n_contaminated,
                      other_checks_failures=sum(int(r["failed"]) for r in read(checked / "Checks.csv")),
                      focused_failures=len(checks.failed), support_max_abs=max(r["max_abs"] for r in support))
    write(out / "Checks_Native.csv", read(checked / "Checks.csv"))
    if checks.failed:
        write(out / "Check_Failures_F1.csv", checks.failed)
    if (checked / "Check_Failures.csv").exists():
        write(out / "Check_Failures_Native.csv", read(checked / "Check_Failures.csv"))
    (out / "Validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    print(json.dumps(validation))
    return int(bool(checks.failed or validation["other_checks_failures"]))


if __name__ == "__main__":
    sys.exit(main())
