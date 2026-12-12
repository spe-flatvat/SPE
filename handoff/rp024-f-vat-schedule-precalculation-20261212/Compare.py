"""Build the requested comparison against the immutable Stage B controls."""
from collections import Counter
import json
import math

from pathlib import Path
import runpy

_schema = runpy.run_path(str(Path(__file__).with_name("Run.py")))
METRICS, PERIODS, VAT = (_schema[name] for name in ("METRICS", "PERIODS", "VAT"))

KEY = ("condition", "path", "risk_case", "year")


def number(row, field):
    value = row.get(field)
    return None if value in ("", None) else float(value)


def delta(new, old):
    return new-old if new is not None and old is not None else None


def comparison(row, field, old, new, sq=None, n3=None, off=None):
    row.update({
        field+"_current_F": old,
        field+"_revised_F": new,
        field+"_revised_minus_current": delta(new, old),
        field+"_current_minus_SQ": delta(old, sq),
        field+"_revised_minus_SQ": delta(new, sq),
        field+"_current_minus_N3": delta(old, n3),
        field+"_revised_minus_N3": delta(new, n3),
    })
    if off is not None:
        row[field+"_revised_off_minus_current_off"] = off


def compare(integrated, write_csv, output, controls, annual, detail, residuals, jobs, risks):
    rows, schedule, outcomes = [], [], []
    errors, convergence, funding = {}, Counter(), Counter()
    for condition, path in jobs:
        for risk in risks:
            group = condition, path, risk
            for i, year in enumerate(integrated.YEARS):
                key = (*group, "F", year)
                current = controls["candidate"][key]
                replay = annual["CURRENT", *key]
                revised = annual["REVISED", *key]
                row = dict(zip(KEY, (*group, year)))
                old_vat = detail["CURRENT", *group][0][i]
                new_vat = detail["REVISED", *group][0][i]
                for field in METRICS:
                    a, b, c = (number(r, field) for r in (current, replay, revised))
                    if a is not None and b is not None:
                        errors[field] = max(errors.get(field, 0.), abs(a-b))
                        integrated.close(a, b, f"fixed Stage B replay {key} {field}", 1e-8)
                    if year == 2026 and a is not None and c is not None:
                        integrated.close(a, c, f"2026 {key} {field}", 1e-8)
                    off = delta(number(annual.get(("REVISED_VAT_OFF", *key), {}), field),
                                number(controls["VAT_OFF"].get(key, {}), field))
                    if field == "vat_added_target_nominal_trn" and off is not None:
                        off = 0.0
                    comparison(row, field, a, c,
                               number(controls["candidate"][*group, "SQ", year], field),
                               number(controls["candidate"][*group, "N3", year], field), off)
                convergence[group] += revised["resolution_converged"] != "True"
                if float(revised["funding_over_nominal_trn"]) > 1e-9:
                    funding[group] += 1
                row.update(revised_recovery_iterations=revised["resolution_iterations"],
                           revised_recovery_converged=revised["resolution_converged"],
                           current_recovery_converged=current["resolution_converged"])
                for field in VAT:
                    a, b = number(old_vat, field), number(new_vat, field)
                    if year == 2026 and a is not None and b is not None:
                        integrated.close(a, b, f"2026 VAT {key} {field}")
                    row.update({field+"_current_F": a, field+"_revised_F": b,
                                field+"_revised_minus_current": delta(b, a)})
                revised_rates = ((.10, .08) if year==2026 else (.10, .01) if year<2030 else
                                 (.08, .08) if year<2033 else (.05, .05))
                current_rates = ((.10, .08) if year==2026 else (.10, .0) if year<2030 else
                                 (.08, .08) if year<2035 else (.05, .05))
                assert (new_vat["standard_rate"],new_vat["food_rate"]) == revised_rates, key
                assert (old_vat["standard_rate"],old_vat["food_rate"]) == current_rates, key
                coverages = {}
                for field in sorted(k for k in new_vat if k.endswith("_coverage")):
                    a, b = old_vat[field], new_vat[field]
                    if "small" in field:
                        integrated.close(a, b, "unchanged small business schedule")
                    else:
                        full = detail["CURRENT", *group][0][-1][field]
                        integrated.close(a, full * min(1., max(0., (year-2034)/3)),
                                         "current sector ramp")
                        integrated.close(b, 0. if year<2038 else full, "revised sector coverage")
                    coverages[field+"_current_F"] = a
                    coverages[field+"_revised_F"] = b
                assert coverages, "VAT sector coverage trace missing"
                # Replace the inherited export display with the actual residual
                # used by the revised runtime. The fixed control stays unchanged.
                added = .25*max(0., residuals[condition, path][i]) if i else 0.
                row["vat_added_target_nominal_trn_revised_F"] = added
                row["vat_added_target_nominal_trn_revised_minus_current"] = added-float(current["vat_added_target_nominal_trn"])
                for comparator in ("SQ","N3"):
                    row[f"vat_added_target_nominal_trn_revised_minus_{comparator}"] = added
                schedule.append(dict(zip(KEY, (*group,year))) | coverages |
                                dict(revised_pilot_residual_nominal_trn=residuals[condition,path][i],
                                     revised_added_investment_target_nominal_trn=added))
                rows.append(row)
            group_rows = rows[-30:]
            for start, end in PERIODS:
                period = [r for r in group_rows if start <= r["year"] <= end]
                flow_metrics = ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","consumption_tax",
                                "household_resource_nominal_trn","consumption_real_trn","investment_real_trn",
                                "pb","central_net_issuance","central_uncovered_need","repairs_real_trn",
                                "public_reconstruction_nominal_trn","modeled_VAT_trn")
                result = dict(condition=condition,path=path,risk_case=risk,start_year=start,end_year=end)
                for field in flow_metrics:
                    for variant in ("current_F","revised_F","revised_minus_current",
                                    "current_minus_SQ","revised_minus_SQ","current_minus_N3","revised_minus_N3"):
                        name = field+"_"+variant
                        values = [r.get(name) for r in period]
                        result[name] = math.fsum(values) if all(v is not None for v in values) else None
                outcomes.append(result)
    assert len(rows)==len(jobs)*len(risks)*30 == len({tuple(r[k] for k in KEY) for r in rows})
    write_csv(output/"Annual.csv", rows)
    write_csv(output/"Major_Years.csv", [r for r in rows if r["year"] in
              (2026,2027,2029,2030,2032,2033,2034,2035,2037,2038,2045,2055)])
    write_csv(output/"Period_Totals.csv", outcomes)
    write_csv(output/"Schedule_Trace.csv", schedule)
    (output/"Validation.json").write_text(json.dumps(dict(
        annual_rows=len(rows), fixed_replay_max_absolute_error=errors,
        unavailable_indicators=["actual sovereign debt", "gross issuance and refinancing",
                                "official CPI", "fully calibrated sector VAT or household income"],
        comparison_null="Empty field denotes N/A, including F-only VAT incidence without fixed SQ/N3 equivalent.",
        checks=["complete annual keys", "2026 equality", "actual statutory rates",
                "actual broadening and small business coverage", "inherited C5, household and recovery identities"],
        revised_unconverged=[dict(zip(KEY[:3], k), years=n) for k,n in convergence.items() if n],
        revised_funding_over_tolerance=[dict(zip(KEY[:3], k), years=n) for k,n in funding.items() if n]),
        ensure_ascii=False, indent=2)+"\n")
