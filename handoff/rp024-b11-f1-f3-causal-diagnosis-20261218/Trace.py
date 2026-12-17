"""Attribute the B11 findings from pinned annual and investment ledgers."""
import argparse
import csv
from itertools import product
import json
from pathlib import Path
from statistics import mean

ROUTES = ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT")
RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
POLICIES = ("SQ", "F", "N3")
MODES = ("B113_uniform", "B113_reallocation")
YEARS = range(2026, 2056)


def load(path, keys):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    index = {tuple(row[k] for k in keys): row for row in rows}
    assert len(index) == len(rows), path
    return index


def value(row, key):
    return float(row[key])


def optional(row, key):
    item = row.get(key)
    return None if item in (None, "", "N/A") else float(item)


def write(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def close(actual, expected, tolerance=2e-10):
    error = abs(actual - expected)
    assert error < tolerance, (actual, expected)
    return error


def factor(annual, year, config):
    if year == 2026:
        return 0., 1.
    prior = annual[year - 1]
    demand = value(prior, "desired_real_trn")
    lag = max(0., demand - value(prior, "real_gdp_trn")) / max(demand, 1e-12)
    return lag, 1. - min(config["labor_cap"], config["labor_response"] * lag)


def weakness(annual, year):
    if year <= 2026:
        return 0.
    current, prior = annual[year], annual[year - 1]
    output, demand = (value(current, name) for name in ("real_gdp_trn", "desired_real_trn"))
    sales_growth = output / value(prior, "real_gdp_trn") - 1.
    order_growth = demand / value(prior, "desired_real_trn") - 1.
    slack = max(0., 1. - output / value(current, "supply_potential_real_trn"))
    return min(slack, max(0., -order_growth, -sales_growth))


def skill(annual, year):
    persistent = min(weakness(annual, year - 1), weakness(annual, year - 2))
    return persistent, 1. - min(.005, .1 * persistent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("b11", "b10", "claude", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cases = json.loads((args.b11 / "Cases.json").read_text())
    schedule = json.loads((args.b11 / "Native_Schedules.json").read_text())
    expected_f2 = load(args.claude / "Results/Funding_Base_Exceptions_B11.csv", ("mode", "risk"))
    f1, f2, f3 = [], [], []
    maxima = {}
    counts = dict(finance_rows=0, preprice_rows=0, price_effect_rows=0, price_formula_rows=0, skill_rows=0)

    def check(name, a, b, tolerance=2e-10):
        maxima[name] = max(maxima.get(name, 0.), close(a, b, tolerance))

    for route in ROUTES:
        keys = ("risk_case", "policy", "year")
        base = load(args.b10 / f"Annual_{route}_OFF.csv", keys)
        capital = load(args.b10 / f"Capital_{route}_OFF.csv", keys)
        for mode, risk in product(MODES, RISKS):
            config = schedule[f"{mode}__{route}"]["b6"]
            assert (config["labor_cap"], config["labor_response"]) == (.01, .1)
            annual = load(args.b11 / f"Annual/{route}__{mode}__{risk}.csv", ("policy", "year"))
            invest = load(args.b11 / f"Investment/{mode}__{route}__{risk}.csv", ("policy", "year"))
            for policy in POLICIES:
                a11 = {y: annual[policy, str(y)] for y in YEARS}
                a10 = {y: base[risk, policy, str(y)] for y in YEARS}
                for year in YEARS:
                    x, z = invest[policy, str(year)], capital[risk, policy, str(year)]
                    identity = dict(route=route, mode=mode, risk=risk, policy=policy, year=year)
                    lag11, response11 = factor(a11, year, config)
                    lag10, response10 = factor(a10, year, config)
                    w11, skill11 = skill(a11, year)
                    _, skill10 = skill(a10, year)
                    check("F3_weakness_B11", value(x, "prevailing_weakness"), w11)
                    counts["skill_rows"] += 1
                    idx11, idx10 = value(x, "labor_index"), value(z, "labor_index")
                    base11, base10 = idx11 / (response11 * skill11), idx10 / (response10 * skill10)
                    check("F3_unadjusted_index", base11, base10)
                    relative = idx11 / idx10
                    capacity_relative = relative ** .65
                    check("F3_capacity_factor_B11", value(x, "capacity_labor_factor"), idx11 ** .65)
                    f3.append(dict(**identity, lag_B10=lag10, lag_B11=lag11,
                                   B6_B10=response10, B6_B11=response11, skill_B10=skill10, skill_B11=skill11,
                                   native_index_B10=base10, native_index_B11=base11, labor_B10=idx10, labor_B11=idx11,
                                   labor_delta_pct=100*(relative-1.), supply_labor_delta_pct=100*(capacity_relative-1.),
                                   supply_labor_delta_real_trn=value(x, "capacity")*(1.-1./capacity_relative)))
                    prev_gdp = value(a11[year - 1], "real_gdp_trn") if year > 2026 else None
                    frame = cases[mode]["cap"] * prev_gdp if prev_gdp is not None else 0.
                    ordinary, margin = value(x, "ordinary_finance"), value(x, "preceding_operating_proxy")
                    precap = value(x, "before_price_funding_cap")
                    realcap = value(x, "ordinary_funding_cap")
                    price_effect = optional(x, "funding_price_effect")
                    wanted, authorized = value(x, "ordinary_wanted"), value(x, "ordinary_authorized")
                    check("F2_GDP_envelope", ordinary, frame)
                    counts["finance_rows"] += 1
                    check("F2_margin_ceiling", precap, min(frame, max(0., margin)))
                    counts["preprice_rows"] += 1
                    factor_price = 1.
                    if year > 2026:
                        contract = value(a11[year - 1], "implicit_gdp_deflator") * 1.02
                        factor_price = .5 * (1. + contract / value(a11[year], "implicit_gdp_deflator"))
                    check("F2_price_formula", realcap, min(precap, precap * factor_price))
                    counts["price_formula_rows"] += 1
                    if price_effect is not None:
                        check("F2_price_effect", realcap, precap + price_effect)
                        counts["price_effect_rows"] += 1
                    check("F2_authorization", authorized, min(realcap, wanted))
                    affected = frame - precap > 1e-6
                    assert not affected or (route.startswith("A_") and policy == "N3")
                    if route.startswith("A_") and policy == "N3":
                        f2.append(dict(**identity, previous_gdp=prev_gdp, ordinary_finance=ordinary,
                                       preceding_operating_proxy=margin, before_price_funding_cap=precap,
                                       cap_minus_envelope=precap-frame, implied_base_ratio=precap/frame if frame else None,
                                       finance_price_factor_recovered=factor_price, funding_price_effect=price_effect,
                                       funding_cap=realcap, wanted=wanted,
                                       authorized=authorized, authorization_lost_to_final_cap=wanted-authorized,
                                       formation=value(x, "formation"), binding=a11[year]["binding"]))
                        sq = value(invest["SQ", str(year)], "legacy_demand_core")
                        old_sq = value(capital[risk, "SQ", str(year)], "legacy_demand_core")
                        legacy11, legacy10 = value(x, "legacy_demand_core"), value(z, "legacy_demand_core")
                        projected = sq * response11 ** .65
                        check("F1_B11", legacy11, projected)
                        check("F1_B10", legacy10, old_sq * response10 ** .65)
                        check("F1_SQ_core_unchanged", sq, old_sq)
                        check("F1_F_core_unchanged", value(invest["F", str(year)], "legacy_demand_core"),
                              value(capital[risk, "F", str(year)], "legacy_demand_core"))
                        f1.append(dict(**identity, b11_lag=lag11, b10_lag=lag10, b11_b6_factor=response11,
                                       b10_b6_factor=response10, sq_legacy=sq, n3_legacy_B11=legacy11,
                                       n3_legacy_B10=legacy10, n3_legacy_predicted=projected,
                                       B11_minus_SQ=legacy11-sq, B10_minus_SQ=legacy10-old_sq,
                                       B11_minus_B10=legacy11-legacy10, provenance=x["provenance"]))

    summary = []
    for mode, risk in product(MODES, RISKS):
        a = [r for r in f1 if r["mode"] == mode and r["risk"] == risk and abs(r["B11_minus_SQ"]) > 1e-6]
        b = [r for r in f2 if r["mode"] == mode and r["risk"] == risk and r["cap_minus_envelope"] < -1e-6]
        independent = expected_f2[mode, risk]
        assert (len(b), b[0]["year"], b[-1]["year"]) == tuple(
            int(independent[k]) for k in ("n_years", "first_year", "last_year"))
        check("F2_Claude_max_gap", float(independent["max_gap_trn"]), -min(x["cap_minus_envelope"] for x in b))
        summary.append(dict(mode=mode, risk=risk, F1_rows=len(a), F1_first=a[0]["year"],
                            F1_last=a[-1]["year"], F1_min_B11_vs_SQ=min(x["B11_minus_SQ"] for x in a),
                            F1_min_B11_vs_B10=min(x["B11_minus_B10"] for x in a),
                            F2_rows=len(b), F2_first=b[0]["year"], F2_last=b[-1]["year"],
                            F2_min_cap_vs_envelope=min(x["cap_minus_envelope"] for x in b),
                            F2_min_implied_ratio=min(x["implied_base_ratio"] for x in b),
                            F2_affected_authorization_rows=sum(x["authorization_lost_to_final_cap"] > 1e-6 for x in b)))
    for name, rows in (("F1_Trace", f1), ("F2_Trace", f2), ("F3_Trace", f3), ("A_N3_Summary", summary)):
        write(args.out / (name + ".csv"), rows)
    info = dict(max_absolute_residual=maxima, checks=counts, F1_rows=len(f1), F2_rows=len(f2), F3_rows=len(f3),
                F3_first_different_year=min(r["year"] for r in f3 if abs(r["labor_delta_pct"]) > 1e-8),
                F3_different=sum(abs(r["labor_delta_pct"]) > 1e-8 for r in f3),
                F3_lower=sum(r["labor_delta_pct"] < -1e-8 for r in f3),
                F3_higher=sum(r["labor_delta_pct"] > 1e-8 for r in f3),
                F3_skill_diff=sum(abs(r["skill_B11"]-r["skill_B10"]) > 1e-12 for r in f3),
                F3_B6_only_mean_pct=mean(100*(r["B6_B11"]/r["B6_B10"]-1) for r in f3),
                F3_skill_only_mean_pct=mean(100*(r["skill_B11"]/r["skill_B10"]-1) for r in f3),
                F3_B11_min_skill=min(r["skill_B11"] for r in f3),
                F3_B10_min_skill=min(r["skill_B10"] for r in f3))
    for key in ("labor_delta_pct", "supply_labor_delta_pct", "supply_labor_delta_real_trn"):
        values = [r[key] for r in f3]
        info[key] = dict(mean=mean(values), minimum=min(values), maximum=max(values))
    (args.out / "Validation.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
