"""Build comparison tables from fixed SPE exports. Python 3.10+, standard library."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import subprocess


NA = "N/A"
GG = "GENERAL_GOVERNMENT"
MAIN = "CENTRAL_ESTIMATE"
FLOWS = ("real_gdp_trn", "nominal_gdp_trn", "pb", "balance", "net_interest")
STOCKS = ("conditional_debt", "conditional_assets", "conditional_uncovered_accrual_need")
FISCAL = """income_tax corporate_tax consumption_tax other_tax social_contributions other_revenue
pension medical care other_benefits education primary_revenue primary_expenditure revenue expenditure
pb balance net_interest interest_paid interest_received accrual_financing_need
conditional_net_interest conditional_balance conditional_net_issuance conditional_net_debt
conditional_debt conditional_assets conditional_uncovered_accrual_need cash_financing_need
actual_debt actual_assets actual_issuance""".split()
MACRO = """real_gdp_trn nominal_gdp_trn population real_pc_yen nominal_pc_yen deflator_index
effective_labor risk_factor input_inflation_pct""".split()


def number(value):
    if value in ("", None, NA):
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"Non-finite number: {value}")
    return result


def difference(left, right):
    return None if left is None or right is None else left - right


def complete_sum(values):
    values = list(values)
    return math.fsum(values) if values and None not in values else None


def indexed(rows, *fields):
    index = {}
    for row in rows:
        key = tuple(row[f] for f in fields)
        if key in index:
            raise ValueError(f"Duplicate key {fields}: {key}")
        index[key] = row
    return index


def close(a, b, tolerance=1e-7):
    return a is not None and b is not None and abs(a-b) <= tolerance


def write_csv(path, rows):
    columns = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, columns, restval=NA, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: NA if v is None else v for k, v in row.items()} for row in rows)


def digest(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


class Comparison:
    def __init__(self, root, config):
        self.root, self.config = root, config
        self.receipts, self.tables = [], defaultdict(list)
        self.checks, self.exclusions = Counter(), Counter()
        self.start, self.end = config["years"]
        self.years = list(range(self.start, self.end+1))
        self.scopes = config["scopes"]
        self.conditions = config["conditions"]
        self.policies = config["policies"]
        self.base = config["baseline"]
        self.common = config["common_variants"]

    def check(self, name, test, key=None):
        if not test:
            raise ValueError(f"{name}: {key}")
        self.checks[name] += 1

    def read(self, source, file=None):
        path = f'handoff/{source["folder"]}/{file or source["file"]}'
        ref = source["ref"]
        if len(ref) != 40 or any(c not in "0123456789abcdef" for c in ref):
            raise ValueError(f"Expected pinned commit: {ref}")
        data = subprocess.check_output(["git", "-C", str(self.root), "show", f"{ref}:{path}"])
        self.receipts.append(dict(commit=ref, path=path, **digest(data)))
        decoded = data.decode("utf-8-sig")
        if path.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(decoded))
            if len(set(reader.fieldnames)) != len(reader.fieldnames):
                raise ValueError(f"Duplicate CSV column: {path}")
            rows = list(reader)
            self.check("csv_schema", all(None not in row and None not in row.values() for row in rows), path)
            columns = source.get("column_maps", {}).get(file or source.get("file"), {})
            if columns:
                for row in rows:
                    for upstream, canonical in columns.items():
                        if canonical != upstream and canonical in row:
                            raise ValueError(f"Column mapping collision: {path}: {canonical}")
                        row[canonical] = row.pop(upstream)
            for row in rows:
                if "year" in row:
                    row["year"] = int(row["year"])
            return rows
        return json.loads(decoded) if path.endswith(".json") else decoded

    def case_rows(self, rows, conditions, scopes):
        idx = indexed(rows, "condition", "year", "scope")
        expected = set(itertools.product(conditions, self.years, scopes))
        self.check("expected_case_keys", not (idx.keys()-expected), list(idx.keys()-expected)[:3])
        self.exclusions["absent_case_keys"] += len(expected-idx.keys())
        return {key: idx.get(key, {}) for key in sorted(expected)}

    def fiscal_checks(self, row, key):
        for output, left, right in (
            ("pb", "primary_revenue", "primary_expenditure"),
            ("balance", "pb", "net_interest"),
            ("conditional_balance", "pb", "conditional_net_interest"),
            ("conditional_net_debt", "conditional_debt", "conditional_assets"),
        ):
            a, b, c = (number(row.get(k)) for k in (output, left, right))
            if None in (a,b,c):
                self.exclusions[f"identity_inputs_{output}"] += 1
            else:
                self.check(f"identity_{output}", close(a, b-c), key)
        for field in ("cash_financing_need", "actual_debt", "actual_assets", "actual_issuance"):
            self.check("actual_NA", number(row.get(field)) is None, (key, field))

    def compile(self):
        files = self.config["fiscal_files"]
        macro_rows = self.read(self.config["macro"])
        macro = indexed(macro_rows, "case", "condition", "year")
        redemption = indexed(self.read(self.config["redemption"]), "scenario", "condition", "year")
        main, sens = {}, {}
        for policy, cfg in self.policies.items():
            primary = self.case_rows(self.read(cfg, files["annual"]), self.conditions, self.scopes)
            residual = self.case_rows(self.read(cfg, files["residual"]), self.conditions, self.scopes)
            originals = self.read(cfg, files["original"])
            self.tables["Original_Reference"] += [dict(policy=policy, **r) for r in originals]
            manifest = self.read(cfg, "Manifest.json")
            listed = {f["path"]: f for f in manifest["files"]}
            source_checks = self.read(cfg, "Validation.json")
            self.tables["Reused_Validation"].append(dict(policy=policy, status=source_checks["status"],
                                                        upstream_total=source_checks.get("total")))
            options = self.read(cfg, files["sensitivity"])
            permitted = set(self.common) | ({cfg["specific"]} if "specific" in cfg else set())
            self.check("declared_sensitivity", {r["variant"] for r in options} <= permitted, policy)
            for key, row in primary.items():
                if row:
                    self.check("main_variant", row["variant"] == MAIN, (policy, key))
                main[policy, *key] = self.merge(policy, MAIN, key, row, macro.get((cfg.get("main_macro_case",policy), *key[:2]), {}))
                for field, value in residual[key].items():
                    if field not in ("condition", "year", "scope"):
                        main[policy, *key]["residual_"+field] = value
            for variant in sorted(permitted):
                common = variant in self.common
                eligible = self.conditions if common else cfg.get("specific_conditions", ["C","D"])
                selected = self.case_rows([r for r in options if r["variant"] == variant], eligible, self.scopes)
                for key, row in selected.items():
                    case = cfg.get("macro_case",policy) if not common else cfg.get("main_macro_case",policy)
                    series = redemption if not common and cfg.get("specific_macro_source") == "redemption" else macro
                    for field in cfg.get("unchanged_sensitivity_fields", []):
                        if common and row and number(row.get(field)) is None:
                            fixed = main[policy,*key][field]
                            row[field] = fixed
                            if fixed is not None:
                                self.check("unchanged_asset_stock_by_rule", primary[key]["conditional_asset_acquisition"] in ("0.0","0")
                                           and primary[key]["conditional_asset_disposal"] in ("0.0","0")
                                           and primary[key]["conditional_asset_sfa"] in ("0.0","0"), (policy,variant,key))
                    if common and row and number(row.get("conditional_net_debt")) is None:
                        row["conditional_net_debt"] = difference(number(row.get("conditional_debt")),
                                                                 number(row.get("conditional_assets")))
                    sens[variant, policy, *key] = self.merge(policy, variant, key, row, series.get((case, *key[:2]), {}))
                    if variant == "FUNDING_NO_NEW_CREDIT" and row:
                        self.check("zero_new_credit", close(number(row.get("conditional_net_issuance")), 0), key)
                    if common and row:
                        for field in ("pb", "balance", "net_interest", "conditional_debt"):
                            observed = number(row.get(field+"_delta_vs_central_estimate"))
                            expected = difference(number(row.get(field)), main[policy,*key][field])
                            if observed is not None and expected is not None:
                                self.check("fixed_sensitivity_delta", close(observed, expected), (policy,variant,key,field))
            if "bridge" in cfg:
                self.bridge(policy, cfg, self.read(cfg, files["bridge"]), self.read(cfg, files["flows"]), main)
            for receipt in self.receipts:
                if receipt["commit"] == cfg["ref"] and (entry := listed.get(Path(receipt["path"]).name)):
                    self.check("upstream_manifest_bytes", all(receipt[k]==entry[k] for k in ("sha256","bytes")),
                               receipt["path"])
        self.rank_and_delta(main)
        common_sens, specific = {}, []
        for (variant, policy, condition, year, scope), row in sens.items():
            central = main[policy, condition, year, scope]
            for metric in FLOWS + STOCKS:
                row[metric+"_delta_vs_main"] = difference(row[metric], central[metric])
            if variant in self.common:
                row["comparison_variant"] = variant
                common_sens.setdefault(variant, {})[policy,condition,year,scope] = row
            else:
                baseline = main[self.base, condition, year, scope]
                for metric in FLOWS + STOCKS:
                    row[metric+"_delta_vs_SQ_main"] = difference(row[metric], baseline[metric])
                gap = difference(baseline["real_gdp_trn"], central["real_gdp_trn"])
                gain = row["real_gdp_trn_delta_vs_main"]
                row["initial_shortfall_reduction_pct"] = 100*gain/gap if gap and gap > 0 and gain is not None else None
                specific.append(row)
        self.tables["Annual_Comparison"] = list(main.values())
        self.tables["Key_Years"] = [r for r in main.values() if r["year"] in self.config["key_years"]]
        self.tables["Policy_Sensitivity"] = specific
        self.tables["Comparability"] += [dict(source_contract="legacy matched macro comparison", **r)
                                        for r in self.read(self.config["indicators"])]
        self.tables["Comparability"] += [
            dict(indicator="common_GFS_PB_balance_net_interest",status="COMPARABLE_NON_ADOPTED",
                 coverage_or_limitation="Same model fiscal boundary, distinct from original partial fiscal accounts"),
            dict(indicator="common_GFS_pension_medical_care",status="COMPARABLE_NON_ADOPTED",
                 coverage_or_limitation="Booked fiscal flows only. Household incidence and service outcomes require matched data"),
            dict(indicator="education",status=NA,
                 coverage_or_limitation="Comparable common education spending total requires baseline education perimeter and provider coverage"),
        ]
        self.benefits(main)
        self.improvement(main)
        self.cumulative(MAIN, main)
        for variant, comparison in common_sens.items():
            self.rank_and_delta(comparison)
            for key, row in comparison.items():
                row["common_rule"] = self.common[variant]
                for metric in FLOWS + STOCKS:
                    a, b = row[metric+"_rank"], main[key][metric+"_rank"]
                    row[metric+"_rank_changed"] = None if None in (a,b) else a != b
                    delta = row[metric+"_delta_vs_SQ"]
                    old = main[key][metric+"_delta_vs_SQ"]
                    row[metric+"_sign_reversal_vs_SQ"] = None if None in (delta,old) else delta*old < 0
            self.tables["Sensitivity_Comparison"] += list(comparison.values())
            self.cumulative(variant, comparison)
        self.specific_summary(specific)
        self.robustness(main, common_sens)
        for key, row in main.items():
            policy, condition, year, scope = key
            initial = main[policy, condition, self.start, scope]
            for metric in FLOWS + STOCKS:
                row[metric+"_delta_vs_initial"] = difference(row[metric], initial[metric])
        for policy, anchors in self.config.get("anchors_2055_C", {}).items():
            row = main[policy, "C", self.end, GG]
            for metric, expected in zip(("real_gdp_trn", "pb", "conditional_debt"), anchors):
                self.check("2055_C_pin", close(row[metric], expected, .000501), (policy, metric, row[metric]))
        try:
            indexed([dict(k=1), dict(k=1)], "k")
        except ValueError:
            self.check("duplicate_rejection", True)
        else:
            self.check("duplicate_rejection", False)
        self.check("missing_propagation", complete_sum([1,None]) is None and difference(None,0) is None)
        self.tables["N3_Tax_Calibration"] = self.read(self.config["n3_tax"])
        self.tables["N3_Authority"] = self.read(self.policies["N3"], "Authority_Annual.csv")
        for row in self.tables["N3_Authority"]:
            self.check("authority_lower_bound_and_actual_NA",
                       number(row["confirmed_authority_lower_trn"]) == 0 and
                       number(row["actual_available_trn"]) is None)
        for name in ("f_inclusion", "fiscal_runtime"):
            self.read(self.config[name])
        self.validate_comparison(main, common_sens)
        return self.tables

    def merge(self, policy, variant, key, fiscal, macro):
        condition, year, scope = key
        row = dict(policy=policy, condition=condition, price_risk_condition=self.conditions[condition],
                   year=year, scope=scope, variant=variant, fiscal_state="NON_ADOPTED",
                   funding_state="CONDITIONAL_ONLY", fiscal_join="OK" if fiscal else "N/A",
                   macro_join="OK" if macro else "N/A", fiscal_unit=self.config["units"]["fiscal"],
                   real_gdp_unit=self.config["units"]["real_gdp_trn"])
        row.update({field: number(fiscal.get(field)) for field in FISCAL})
        row.update({field: number(macro.get(field)) for field in MACRO})
        if not macro:
            self.exclusions["missing_macro_join"] += 1
        if fiscal and macro:
            self.check("nominal_gdp_join", close(number(fiscal.get("nominal_gdp")), row["nominal_gdp_trn"]), (policy,variant,key))
        if year == self.start and macro:
            for field, expected in self.config["macro_initial"].items():
                self.check("macro_initial", close(row[field], expected), (policy,variant,key,field))
        self.fiscal_checks(fiscal, (policy,variant,key))
        for field in ("pb","balance","net_interest","primary_revenue","primary_expenditure",*STOCKS):
            row[field+"_pct_gdp"] = (100*row[field]/row["nominal_gdp_trn"]
                                    if row[field] is not None and row["nominal_gdp_trn"] else None)
        for field in ("booked_hypothetical_I", "F_HH_median_real_2026_yen", "original_N3_partial_pb",
                      "original_N3_partial_debt", "original_N3_partial_assets"):
            if field in fiscal:
                row[field] = number(fiscal[field])
        return row

    def rank_and_delta(self, rows):
        for condition, year, scope in itertools.product(self.conditions, self.years, self.scopes):
            cohort = [rows[p,condition,year,scope] for p in self.policies]
            base = rows[self.base, condition, year, scope]
            for row in cohort:
                previous = rows.get((row["policy"],condition,year-1,scope), {})
                for metric in ("real_gdp_trn","nominal_gdp_trn"):
                    before = previous.get(metric)
                    row[metric+"_growth_pct"] = 100*(row[metric]/before-1) if before and row[metric] is not None else None
                for metric in (FLOWS + STOCKS if row["variant"] != MAIN else FISCAL + MACRO):
                    row[metric+"_delta_vs_SQ"] = difference(row[metric],base[metric])
            for metric in FLOWS + STOCKS:
                vals = [r[metric] for r in cohort]
                if None in vals:
                    self.exclusions["rank_input_missing"] += 1
                for row in cohort:
                    value = row[metric]
                    low_first = metric == "net_interest" or metric in ("conditional_debt","conditional_uncovered_accrual_need")
                    rank = None if None in vals else 1 + sum(v < value-1e-8 if low_first else v > value+1e-8 for v in vals)
                    row[metric+"_rank"] = rank
                    if rank is not None:
                        self.check("valid_rank", 1 <= rank <= len(cohort), (metric, condition, year, scope))

    def robustness(self, main, sensitivities):
        for variant, rows in sensitivities.items():
            for condition in self.conditions:
                for left,right in itertools.combinations(self.policies,2):
                    for field in ("real_gdp_trn","pb","balance","net_interest",*STOCKS):
                        pairs = []
                        for year in self.years:
                            a,b = (left,condition,year,GG),(right,condition,year,GG)
                            pairs.append((difference(main[a][field],main[b][field]),
                                          difference(rows[a][field],rows[b][field])))
                        comparable = [(a,b) for a,b in pairs if None not in (a,b)]
                        def sign(value):
                            return 0 if abs(value) <= 1e-8 else (1 if value > 0 else -1)
                        changed = [(y,a,b) for y,(a,b) in zip(self.years,pairs) if None not in (a,b)
                                   and sign(a) != sign(b)]
                        reversed_years = [y for y,a,b in changed if sign(a)*sign(b)<0]
                        self.tables["Sensitivity_Robustness"].append(dict(
                            variant=variant,condition=condition,left=left,right=right,metric=field,
                            comparable_years=len(comparable),strict_reversal_years=" ".join(map(str,reversed_years)),
                            changed_including_ties=len(changed),
                            terminal_main_gap=pairs[-1][0],terminal_sensitivity_gap=pairs[-1][1],
                            cumulative_main_gap=complete_sum(a for a,b in pairs) if field in FLOWS else None,
                            cumulative_sensitivity_gap=complete_sum(b for a,b in pairs) if field in FLOWS else None))

    def validate_comparison(self, main, sensitivities):
        for rows in (main, *sensitivities.values()):
            for (policy,condition,year,scope), row in rows.items():
                ref = rows[self.base,condition,year,scope]
                for field in ("risk_factor","input_inflation_pct"):
                    if row[field] is not None and ref[field] is not None:
                        self.check("fixed_matched_risk_price_inputs", close(row[field],ref[field]),
                                   (policy,condition,year,field))
                if year == self.start and row["variant"] == MAIN:
                    for field in ("pb","balance","conditional_assets","conditional_debt"):
                        self.check("fixed_fiscal_initial", close(row[field],ref[field]), (policy,condition,scope,field))
                for field in FLOWS + STOCKS:
                    gap = row[field+"_delta_vs_SQ"]
                    if gap is not None:
                        self.check("differential_identity", close(row[field],ref[field]+gap),
                                   (policy,condition,year,scope,field))
        for condition in ("C","D"):
            n3 = [r for r in self.tables["Policy_Sensitivity_Summary"]
                  if r["policy"]=="N3" and r["condition"]==condition]
            if n3 and "anchors_2055_C" in self.config:
                self.check("fixed_I_peak", n3[0]["I_peak_year"] == 2044, condition)

    def cumulative(self, variant, rows):
        for policy, condition, scope in itertools.product(self.policies,self.conditions,self.scopes):
            series = [rows[policy,condition,year,scope] for year in self.years]
            item = dict(policy=policy, variant=variant, condition=condition, scope=scope, years=len(series))
            for metric in FLOWS:
                values = [r[metric] for r in series]
                gaps = [r[metric+"_delta_vs_SQ"] for r in series]
                item["sum_"+metric] = complete_sum(values)
                item["sum_delta_vs_SQ_"+metric] = complete_sum(gaps)
                item["last_"+metric] = values[-1]
                if item["sum_delta_vs_SQ_"+metric] is not None:
                    total_base = complete_sum(rows[self.base,condition,year,scope][metric] for year in self.years)
                    self.check("cumulative_identity", close(item["sum_"+metric]-total_base,
                                                          item["sum_delta_vs_SQ_"+metric]), (policy,variant,condition,scope,metric))
                if None not in gaps:
                    item[metric+"_worst_SQ_gap_year"] = self.years[min(range(len(gaps)), key=gaps.__getitem__)]
                    item[metric+"_minimum_SQ_gap"] = min(gaps)
                    item[metric+"_maximum_SQ_gap"] = max(gaps)
                if metric in ("pb","balance"):
                    item.update(event_years(metric+"_surplus", self.years, values, 0, strict=True))
                if metric == "real_gdp_trn":
                    item.update(event_years("real_gdp_recovery", self.years[1:], values[1:], values[0]))
                    item.update(event_years("real_gdp_above_SQ", self.years[1:], gaps[1:], 0, strict=True))
            for metric in STOCKS:
                item["last_"+metric] = series[-1][metric]
            self.tables["Cumulative_Comparison"].append(item)

    def bridge(self, policy, cfg, rows, flows, main):
        indexes = indexed(rows, "condition", "year", "scope", "metric")
        groups = defaultdict(list)
        for key, r in sorted(indexes.items()):
            condition, year, scope, metric = key
            econ, direct, inter, total = [number(r[f]) for f in cfg["bridge"]]
            if None not in (econ,direct,inter,total):
                self.check("bridge_identity", close(econ+direct+inter,total), (policy,key))
                if metric in FISCAL:
                    gap = difference(main[policy,*key[:3]][metric],main[self.base,*key[:3]][metric])
                    if gap is not None:
                        self.check("bridge_annual_join", close(total,gap), (policy,key))
            entry = dict(policy=policy,condition=condition,year=year,scope=scope,metric=metric,
                         economic=econ,direct_on_SQ=direct,interaction=inter,total_vs_SQ=total)
            self.tables["Fiscal_Decomposition"].append(entry)
            if metric in FISCAL and metric not in (*STOCKS,"conditional_net_debt","cash_financing_need",
                                                    "actual_debt","actual_assets","actual_issuance"):
                groups[condition,scope,metric].append(entry)
        for (condition,scope,metric), group in groups.items():
            self.tables["Fiscal_Decomposition_Cumulative"].append(dict(
                policy=policy,condition=condition,scope=scope,metric=metric,
                **{field: complete_sum(r[field] for r in group) if len(group)==len(self.years) else None
                   for field in ("economic","direct_on_SQ","interaction","total_vs_SQ")}))
        selected = defaultdict(list)
        for row in flows:
            value = number(row.get("booked_delta"))
            if (value is None or row.get("branch", row.get("case")) != policy
                    or row["side"] not in ("in","out") or row["operation"] not in ("delta","replace")):
                continue
            key = row["condition"], row["year"], row["flow"]
            selected[key].append(value if row["side"]=="in" else -value)
        annual = {key:complete_sum(values) for key,values in selected.items()}
        for condition,year,flow in sorted(annual):
            self.tables["Policy_Flows"].append(dict(policy=policy,condition=condition,year=year,flow=flow,
                booked_PB_effect=annual[condition,year,flow],unit="nominal trillion JPY",
                boundary="fixed policy flow mapping, sum across booked sectors"))
        for condition,flow in sorted({(c,f) for c,y,f in annual}):
            values = [annual.get((condition,y,flow)) for y in self.years]
            self.tables["Policy_Flows_Cumulative"].append(dict(policy=policy,condition=condition,flow=flow,
                booked_PB_effect=complete_sum(values),source_years=sum(v is not None for v in values),
                unit="nominal trillion JPY summed across years"))

    def improvement(self, main):
        bridges = {(r["policy"],r["condition"],r["year"],r["scope"],r["metric"]):r
                   for r in self.tables["Fiscal_Decomposition"]}
        grouped = defaultdict(list)
        for (policy, condition, year, scope), row in main.items():
            if policy == self.base:
                continue
            base = main[self.base,condition,year,scope]
            pb = difference(row["pb"], base["pb"])
            gdp = difference(row["real_gdp_trn"],base["real_gdp_trn"])
            parts = bridges.get((policy,condition,year,scope,"pb"),{})
            income = bridges.get((policy,condition,year,scope,"income_tax"),{}).get("direct_on_SQ")
            adverse = parts.get("direct_on_SQ")
            econ = parts.get("economic")
            seq = [dict(metric="pb_improvement_to_SQ", amount=max(0,-pb), unit="nominal trillion JPY"),
                   dict(metric="pb_improvement_to_zero", amount=max(0,-row["pb"]), unit="nominal trillion JPY")] if pb is not None else []
            if scope == GG and gdp is not None:
                seq.append(dict(metric="real_gdp_improvement_to_SQ",amount=max(0,-gdp),unit="2026 trillion JPY"))
            if adverse is not None and adverse < 0 and econ is not None:
                seq.append(dict(metric="economic_offset_of_direct_pb_pct",amount=100*econ/-adverse,unit="percent"))
            if policy == "N3" and income is not None and pb is not None:
                seq += [dict(metric="pb_vs_SQ_without_direct_income_tax",amount=pb-income,unit="nominal trillion JPY"),
                        dict(metric="pb_without_direct_income_tax",amount=row["pb"]-income,unit="nominal trillion JPY")]
                if income > 0:
                    seq += [dict(metric="direct_income_tax_removal_at_SQ_pb_pct",amount=100*pb/income,unit="percent"),
                            dict(metric="direct_income_tax_removal_at_zero_pb_pct",amount=100*row["pb"]/income,unit="percent")]
            if row["conditional_uncovered_accrual_need"] is not None:
                seq.append(dict(metric="conditional_uncovered_accrual_need",
                                amount=row["conditional_uncovered_accrual_need"],unit="nominal trillion JPY"))
            for entry in seq:
                item = dict(policy=policy,condition=condition,year=year,scope=scope,**entry)
                self.tables["Improvement_Diagnostics"].append(item)
                if entry["unit"] != "percent":
                    grouped[policy,condition,scope,entry["metric"],entry["unit"]].append(entry["amount"])
        for (policy,condition,scope,metric,unit),values in grouped.items():
            self.tables["Improvement_Cumulative"].append(dict(policy=policy,condition=condition,scope=scope,
                metric=metric,unit=unit+" summed across years",amount=complete_sum(values) if len(values)==len(self.years) else None))

    def benefits(self, main):
        for key, row in main.items():
            policy,condition,year,scope = key
            for metric in ("pension","medical","care","education","social_contributions"):
                self.tables["Household_Social_Comparison"].append(dict(
                    policy=policy,condition=condition,year=year,scope=scope,indicator=metric,
                    value=row[metric],delta_vs_SQ=row[metric+"_delta_vs_SQ"],
                    unit="nominal trillion JPY",boundary="common GFS booked amount"))
        for indicator in ("household_cash_income","household_tax_incidence","household_cash_benefit",
                          "household_in_kind_value","household_fixed_basket_purchasing_power"):
            for policy,condition,year in itertools.product(self.policies,self.conditions,self.years):
                self.tables["Household_Social_Comparison"].append(dict(policy=policy,condition=condition,year=year,
                    scope="HOUSEHOLD",indicator=indicator,value=None,delta_vs_SQ=None,unit=NA,
                    boundary="Matched household microdata and common coverage required"))
        for row in self.read(self.config["household"]):
            self.tables["F_Synthetic_Households"].append(dict(boundary="fixed synthetic cells; nominal/2026 yen by column",**row))
        self.tables["N3_Pension_Partial"] = self.read(self.config["n3_pension"])
        self.tables["Comparability"] += [
            dict(indicator="matched_cash_tax_benefit_purchasing_power", status=NA,
                 coverage_or_limitation="Common household weights, tax/benefit incidence and fixed basket required"),
            dict(indicator="education_and_medical_outcomes", status=NA,
                 coverage_or_limitation="Common coverage, service volumes, quality and payer boundaries required"),
            dict(indicator="conditional_stock", status="CONDITIONAL",
                 coverage_or_limitation="Model financial stocks; inter-sector counterpart matrix incomplete"),
            dict(indicator="actual_cash_and_financing", status=NA,
                 coverage_or_limitation="Cash/accrual bridge and actual financial transactions required"),
            dict(indicator="combined_fiscal_sensitivities", status=NA,
                 coverage_or_limitation="Only four standalone common alternatives were run upstream"),
        ]

    def specific_summary(self, rows):
        for (policy, condition), series in group_rows(
            (r for r in rows if r["scope"]==GG), "policy","condition"
        ).items():
            series.sort(key=lambda r:r["year"])
            spending = [r for r in series if (r.get("booked_hypothetical_I") or 0)>0]
            peak = max(spending,key=lambda r:r["booked_hypothetical_I"]) if spending else {}
            last = series[-1]
            gap = complete_sum(r["real_gdp_trn_delta_vs_SQ_main"] for r in series)
            gain = complete_sum(r["real_gdp_trn_delta_vs_main"] for r in series)
            original = difference(gap,gain)
            self.tables["Policy_Sensitivity_Summary"].append(dict(
                policy=policy,condition=condition,variant=last["variant"],last_year=last["year"],
                I_peak_year=peak.get("year"),I_peak_trn=peak.get("booked_hypothetical_I"),
                I_last_spend_year=spending[-1]["year"] if spending else None,
                first_post_I_year=spending[-1]["year"]+1 if spending else None,
                first_post_I_GDP_gap_vs_SQ=next((r["real_gdp_trn_delta_vs_SQ_main"] for r in series
                                                if spending and r["year"]==spending[-1]["year"]+1),None),
                real_GDP_gain_vs_main_2055=last["real_gdp_trn_delta_vs_main"],
                real_GDP_gap_vs_SQ_2055=last["real_gdp_trn_delta_vs_SQ_main"],
                GDP_shortfall_reduction_pct_2055=last["initial_shortfall_reduction_pct"],
                cumulative_real_GDP_gain_vs_main=gain,cumulative_real_GDP_gap_vs_SQ=gap,
                cumulative_shortfall_reduction_pct=100*gain/-original if original and original<0 else None,
                PB_change_2055=last["pb_delta_vs_main"],conditional_debt_change_2055=last["conditional_debt_delta_vs_main"],
                conditional_uncovered_change_2055=last["conditional_uncovered_accrual_need_delta_vs_main"]))


def group_rows(rows, *fields):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row[f] for f in fields)].append(row)
    return grouped


def event_years(label, years, values, threshold, strict=False):
    first, sustained = None, None
    if threshold is not None and None not in values:
        qualifying = [v > threshold+1e-8 if strict else v >= threshold-1e-8 for v in values]
        first = next((year for year, yes in zip(years,qualifying) if yes),None)
        for year, yes in reversed(list(zip(years,qualifying))):
            if not yes:
                break
            sustained = year
    return {label+"_first_year":first,label+"_sustained_year":sustained}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--outdir",type=Path,required=True)
    parser.add_argument("--config",type=Path,default=Path(__file__).with_name("Config.json"))
    args = parser.parse_args()
    task = Comparison(args.root,json.loads(args.config.read_text(encoding="utf-8")))
    tables = task.compile()
    args.outdir.mkdir(parents=True,exist_ok=True)
    for name, rows in sorted(tables.items()):
        write_csv(args.outdir/f"{name}.csv",rows)
    counts = {name:dict(rows=len(tables[name]),case_years=sum(r["scope"]==GG for r in tables[name]))
              for name in ("Annual_Comparison","Sensitivity_Comparison","Policy_Sensitivity")}
    for name, value in (("Dependencies",task.receipts),("Validation",dict(
        status="PASS_DEFINED_COMPARISONS", checks=dict(sorted(task.checks.items())),total=sum(task.checks.values()),
        exclusions=dict(sorted(task.exclusions.items())),coverage=counts,new_macro_fiscal_simulations=0))):
        (args.outdir/f"{name}.json").write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
