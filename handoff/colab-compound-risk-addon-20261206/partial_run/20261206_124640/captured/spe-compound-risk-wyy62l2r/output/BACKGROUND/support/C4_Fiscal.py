"""Reuse M20 common GFS projection and existing policy booking rules."""
from collections import defaultdict
import csv
import html
import io
import json
import math
from pathlib import Path

from C4 import AUDIT, AUDIT_DIR, MODES, YEARS, blob, dump, git, hook

SQ = "f6861604ce1107a42247b6407b877f704798c744"
N3 = "0e815dbe6d3731124f07249b6a02ae9a76b9ca8c"
F = "1239343bd128b60ecdb3ed646df88c48b739363f"
M20 = "235d6e78e4c57d5335a26d8abe0da9429b3462a8"
H = "handoff/chatgpt-"
GG = "GENERAL_GOVERNMENT"
SECTORS = ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")
TAXES = ("income_tax", "corporate_tax", "consumption_tax", "other_tax")
METRICS = ("pb", "balance", "conditional_balance", "conditional_debt",
           "conditional_debt_pct_gdp", "net_interest", "conditional_net_interest",
           "conditional_net_issuance", "conditional_uncovered_accrual_need")


def read_csv(path):
    return list(csv.DictReader(path.open(encoding="utf-8", newline="")))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def near(a, b, label, tol=5e-7):
    if not math.isclose(a, b, rel_tol=1e-11, abs_tol=tol):
        raise ValueError((label, a, b))


def load_rules(repo):
    def policy(pin, folder):
        env = {}
        exec(compile(blob(repo, pin, H + folder + "/Policy.py"), folder, "exec"), env)
        return env["apply"]

    source = blob(repo, SQ, H + "sq-fiscal-completion-20261126/Run.py").decode()
    source = hook(source, "def book(rt, values, sector, y):",
                  "def book(rt, values, sector, y, mode):")
    start = source.index("    entries = rt.build_ledger(")
    end = source.index("    completeness =", start)
    source = source[:start] + "    entries = apply_policy(rt, assembled, sector, y, mode)\n" + source[end:]
    source = hook(source, 'return row["primary_revenue"], row["primary_expense"], gross_capital, audit',
                  'return row["primary_revenue"], row["primary_expense"], gross_capital, audit, {e.category:e.amount for e in entries}')
    source = hook(source, "income,expense,gross_cap,audit=book(rt,v,s,y)",
                  'income,expense,gross_cap,audit,booked=book(rt,v,s,y,mode)\n'
                  '                    v.update({k:booked[k] for k in TAX_KEYS})')
    source = hook(source, "len(sensitivity)==1440", "len(sensitivity)==0")
    ns = {"__name__": "c4_fixed_gfs"}
    exec(compile(source, "c4_fixed_gfs", "exec"), ns)
    ns["VARIANTS"] = ("CENTRAL_ESTIMATE",)
    return ns, policy(N3, "n3-common-fiscal-20261129"), policy(F, "f-common-fiscal-20261129")


def n3_flows(s, t, n, m, local):
    med, smed = t["medical"], s["medical"]
    payer = ("public_clinical_payment_delta_trn", "insurer_clinical_payment_delta_trn")

    def claims(w):
        return w["baseline_insurance_and_public_model_trn"] + sum(w[k] for k in payer)

    def program(w):
        return (w["medical_only_government_cost_delta_trn"] - w[payer[0]]
                - w["government_insurer_transfer_delta_trn"] - w["medical_policy_interest_trn"]
                + w["medical_other_spending_crowded_trn"])

    flows = dict(VAT=t["vat"]["direct_tax"] + local["VAT_increment_vs_fixed_trn"] - s["vat"]["direct_tax"],
                 LABOUR_BUSINESS_TAX=m["policy_labour_business_flat30_tax_delta_trn"],
                 FINANCIAL_TAX=m["policy_household_financial20_tax_delta_trn"],
                 DIVIDEND_TAX=.2 * m["dividend"],
                 CORPORATE_TAX=m["policy_corporate_tax_delta_trn"],
                 REPORTED_ESTATE_TAX=m["policy_wealth_tax_delta_trn"] + local["estate_tax_change_trn"],
                 PUBLIC_PENSION=m["policy_pension_benefit_delta_trn"],
                 PENSION_DIVERSION=-n["pension_contribution_trn"],
                 PUBLIC_PAYROLL=m["policy_public_payroll_delta_trn"],
                 IN_KIND=m["policy_in_kind_trn"],
                 MEDICAL_CLAIMS=claims(med) / claims(smed), MEDICAL_PROGRAM=program(med) - program(smed))
    near(sum(flows[k] for k in tuple(flows)[1:6]), n["policy_tax_delta_trn"], "policy tax components")
    return flows


def inputs(out, mode, path, conditions):
    result = {}
    for c in conditions:
        folder = out / "traces" / mode / f"{c}_{path}"
        sq, native, n3 = json.loads((folder / "common_n3.json").read_text())
        fx = json.loads((folder / "f.json").read_text())[0]
        ft = json.loads((folder / "f/F_Runtime_Trace.json").read_text())["years"]
        trace = json.loads((folder / "C4_Fiscal_Trace.json").read_text())
        cells = defaultdict(list)
        for cell in trace["cells"]:
            cells[cell["year"]].append(cell)
        for i, y in enumerate(YEARS):
            s, t, n, f, w = sq[i], native[i], n3[i], fx[i], ft[i]
            result[c, y, "SQ"] = dict(real=s["Y"], nominal=s["N"], labor=s["labor"],
                                      pop=s["demography"]["population"], wage=s["nominalwage_proxy"],
                                      consumption=s["macro_row"]["household_consumption_real_proxy_trn"],
                                      investment=s["macro_row"]["capital_replacement_investment_real_trn"] + s["I"],
                                      resource=s["macro_row"]["household_disposable_nominal_trn"],
                                      medical=s["medical"]["baseline_insurance_and_public_model_trn"],
                                      remainder=s["medical"]["medical_unassigned_direct_cash_requirement_trn"])
            result[c, y, "F"] = dict(real=f["real_gdp_trn"], nominal=f["nominal_gdp_trn"], labor=w["labor"],
                                     pop=f["population"], wage=w["nominalwage_proxy"],
                                     consumption=f["household_consumption_real_proxy_trn"],
                                     investment=w["I"], resource=f["macro_cash_DI_proxy_trn"],
                                     medical=f["baseline_insurance_and_public_model_trn"],
                                     remainder=f["medical_unassigned_direct_cash_requirement_trn"], policy=f)
            partial, mid, local = trace["partial"][i], trace["mid"][i], trace["local"][i]
            c4_cells = cells[y]
            replay_wage = n["c4_nominal_wage_proxy_man"]
            result[c, y, "N3"] = dict(real=n["real_GDP_trn"], nominal=n["nominal_GDP_trn"], labor=t["labor"],
                                      pop=t["demography"]["population"], wage=replay_wage,
                                      consumption=n["consumption_real_trn"], investment=n["private_investment_real_trn"],
                                      resource=n["household_resource_DI_proxy_trn"],
                                      medical=t["medical"]["baseline_insurance_and_public_model_trn"],
                                      remainder=local["medical_unassigned_trn"],
                                      real_index=trace["index"][i], wage_lag=mid["lagged_wage_factor"],
                                      gross_income=sum(x["income_yen"] * x["households"] for x in c4_cells) / 1e12,
                                      labor_base=n["labor_gross_base_trn"], financial_base=n["financial_gross_base_trn"],
                                      corporate_base=n["corporate_profit_base_trn"], policy_tax=n["policy_tax_delta_trn"],
                                      partial_redemption=partial["cash_debt_redemption_trn"],
                                      partial_gross_redemption=partial["assumed_gross_redemption_trn"],
                                      flows=n3_flows(s, t, n, mid, local))
    return result


def integrate(repo, out, config):
    ns, n3_policy, f_policy = load_rules(repo)
    original_read = ns["read_macros"]
    base_fiscal = list(csv.DictReader(io.StringIO(blob(repo, SQ, H +
        "sq-fiscal-completion-20261126/Annual.csv").decode())))
    base = {(r["condition"], int(r["year"]), r["scope"]): r for r in base_fiscal}
    weights = {tax: {s: float(base["A", 2026, s][tax]) / float(base["A", 2026, GG][tax])
                     for s in SECTORS} for tax in TAXES}
    reference = list(csv.DictReader(io.StringIO(blob(repo, M20, H +
        "common-economic-fiscal-comparison-20261129/Annual_Comparison.csv").decode())))
    fixed = {(r["condition"], int(r["year"]), r["policy"]): r for r in reference if r["scope"] == GG}
    conds = config["conditions"]
    # Fiscal Runtime.py is located in the pinned integrated checkout.
    worktree = out / "fiscal-tree"
    git(repo, "worktree", "add", "--detach", str(worktree), M20)
    rows, verification, base_comparison = [], {}, []
    try:
        for path in config["paths"]:
            datasets = {mode: inputs(out, mode, path, conds) for mode in MODES}
            for mode in MODES:
                for policy in ("SQ", "F", "N3") if mode == "OFF" else ("N3",):
                    dataset = datasets[mode]
                    def read_macros(src):
                        baseline, diag = original_read(src)
                        for c in conds:
                            for y in YEARS:
                                prior = baseline[c, y]
                                r = dataset[c, y, policy]
                                prices = (r["nominal"] / r["real"]) / (600 / 580)
                                baseline[c, y] = dict(prior, real=r["real"], n=r["nominal"], prices=prices,
                                    population=r["pop"], labor=r["labor"], wage=r["nominal"] / r["labor"],
                                    consumption=r["consumption"] * prices, household_resource=r["resource"],
                                    medical=r["medical"], medical_unallocated=r["remainder"],
                                    **{k: prior[k] * r["pop"] / prior["population"] for k in ("age65", "age75", "agechild")})
                        return baseline, diag

                    def apply_policy(rt, amounts, scope, year, c):
                        if c not in conds or policy == "SQ":
                            return rt.build_ledger(rt.Entry(k, year, scope, k, rt.EXTERNAL,
                                "in" if k in rt.PRIMARY_RECEIPTS else "out", value,
                                "SQ common GFS", k, "non_adopted") for k, value in amounts.items())
                        r = dataset[c, year, policy]
                        if policy == "N3":
                            return n3_policy(rt, amounts, scope, year, r["flows"], weights)[0]
                        p = r["policy"]
                        claims = p["baseline_insurance_and_public_model_trn"]
                        factor = (claims + p["public_clinical_payment_delta_trn"]
                                  + p["insurer_clinical_payment_delta_trn"]) / claims
                        return f_policy(rt, amounts, scope, year, p, None, factor, [])

                    ns.update(read_macros=read_macros, apply_policy=apply_policy)
                    run_out = out / "gfs" / f"{path}_{mode}_{policy}"
                    run_out.mkdir(parents=True)
                    ns["run"](worktree, run_out)
                    verification[f"{path}/{mode}/{policy}"] = json.loads((run_out / "Validation.json").read_text())["checks"]
                    gfs = {(r["condition"], int(r["year"]), r["scope"]): r for r in read_csv(run_out / "Annual.csv")}
                    for c in conds:
                        for y in YEARS:
                            p = dataset[c, y, policy]
                            r = gfs[c, y, GG]
                            near(float(r["pb"]), float(r["primary_revenue"]) - float(r["primary_expenditure"]), "GFS PB")
                            for s in SECTORS:
                                sec = gfs[c, y, s]
                                near(float(sec["conditional_debt"]), float(sec["conditional_opening_debt"])
                                     + float(sec["conditional_net_issuance"]), "conditional debt")
                            before = fixed[c, y, policy] if path == config["reference_path"] else None
                            item = dict(condition=c, path=path, mode=mode, year=y, policy=policy,
                                        real_gdp_trn=p["real"], nominal_gdp_trn=p["nominal"],
                                        nominal_wage_proxy_man=p["wage"], real_wage_proxy_man=p["wage"]/(p["nominal"]/p["real"]),
                                        consumption_real_trn=p["consumption"], investment_real_trn=p["investment"],
                                        household_resource_nominal_trn=p["resource"],
                                        **{k:p.get(k) for k in ("real_index", "wage_lag", "gross_income",
                                            "labor_base", "financial_base", "corporate_base", "policy_tax",
                                            "partial_redemption", "partial_gross_redemption")},
                                        **{k:float(r[k]) for k in (*TAXES, *METRICS)},
                                        tax_revenue_trn=sum(float(r[k]) for k in TAXES),
                                        central_conditional_refunding=float(gfs[c,y,"CENTRAL"]["conditional_gross_redemption"]))
                            if before and mode == "OFF":
                                base_comparison.append(dict(condition=c, year=y, policy=policy,
                                    **{k+"_minus_fixed":item[k]-float(before[k]) for k in
                                        ("real_gdp_trn","nominal_gdp_trn","pb","balance","conditional_debt")}))
                            rows.append(item)
                    print("GFS", path, mode, policy, flush=True)
    finally:
        git(repo, "worktree", "remove", "--force", str(worktree))
    finish(repo, out, rows, verification, base_comparison, config)


def finish(repo, out, rows, checks, base_comparison, config):
    from C4 import C5

    def key(r):
        return r["condition"], r["path"], int(r["year"]), r["policy"]

    source = out / "traces"
    c5 = {mode: {key(r): r for r in read_csv(out / "c5" / mode / "C5_Annual.csv")}
          for mode in MODES}
    fixed_diag = list(csv.DictReader(io.StringIO(blob(repo, AUDIT, AUDIT_DIR +
                                     "Results/N3_Income_Index_Diagnostic.csv").decode())))
    reference_c5 = list(csv.DictReader(io.StringIO(blob(repo, C5,
        "handoff/chatgpt-c5-addon-20261203/C5_Annual.csv").decode())))
    fixed_c5_error = max(abs(float(r["real_gdp_trn"])-float(c5["OFF"][key(r)]["real_gdp_trn"]))
                         for r in reference_c5)
    near(fixed_c5_error, 0, "C5 OFF controls", 1e-9)
    diag_error = 0.0
    income_diag_gap = 0.0
    for r in fixed_diag:
        if r["variant"] == "AS_IS":
            record = c5["OFF"][r["condition"], r["path"], int(r["year"]), "N3"]
            diag_error = max(diag_error, abs(float(record["real_gdp_trn"])-float(r["N3_real_GDP_trn"])))
        if r["variant"] == "INCOME_INDEXED":
            record = c5["INCOME"][r["condition"], r["path"], int(r["year"]), "N3"]
            income_diag_gap = max(income_diag_gap, abs(float(record["real_gdp_trn"])-float(r["N3_real_GDP_trn"])))
    near(diag_error, 0, "Claude N3 OFF benchmark", 1e-9)
    index = {(r["mode"], *key(r)):r for r in rows}
    parts = ("total_vs_SQ", "supply_side_core", "supply_absorbed", "demand_C", "demand_I", "demand_other")
    delta_gdp = {}
    summary = []
    for k, baseline in c5["OFF"].items():
        for mode in MODES[1:]:
            result = c5[mode][k]
            diff = {p:float(result[p])-float(baseline[p]) for p in parts}
            near(diff[parts[0]], sum(diff[p] for p in parts[1:]), "C5 delta bridge", 1e-9)
            if k[-1] != "N3" or k[1] == config["reference_path"]:
                near(diff[parts[0]], 0, "unit index / unchanged control", 1e-9)
            delta_gdp[mode, k] = diff
    for r in rows:
        if r["mode"] == "OFF":
            continue
        k = key(r)
        old = index["OFF", *k]
        for name in ("real_gdp_trn", "nominal_gdp_trn", "nominal_wage_proxy_man",
                     "household_resource_nominal_trn", "consumption_real_trn", "investment_real_trn",
                     "gross_income", "labor_base", "financial_base", "policy_tax", "tax_revenue_trn",
                     "pb", "balance", "conditional_debt", "conditional_debt_pct_gdp",
                     "net_interest", "conditional_net_interest", "central_conditional_refunding", "partial_redemption"):
            r["delta_" + name] = r[name]-old[name]
        d = delta_gdp[r["mode"], k]
        near(r["delta_real_gdp_trn"], d["total_vs_SQ"], "C5 and GFS input GDP")
        summary.append(dict(condition=k[0], path=k[1], year=k[2], mode=r["mode"], **d))
        if k[1] == config["reference_path"]:
            for name, value in r.items():
                if name.startswith("delta_"):
                    near(value, 0, "unit index fiscal: "+name, 1e-9)
    gross_checks = 0
    for r in rows:
        if r["policy"] != "N3" or r["mode"] not in ("INCOME", "BOTH"):
            continue
        c, p, y, policy = key(r)
        control = index["WAGE" if r["mode"] == "BOTH" else "OFF", c, p, y, policy]
        previous_factor = (index["BOTH", c, p, y-1, policy]["real_index"]
                           if r["mode"] == "BOTH" and y > 2026 else 1.)
        expected = control["gross_income"] * r["real_index"] / previous_factor
        expected *= r["wage_lag"] / control["wage_lag"]
        near(r["gross_income"], expected, "income and lagged wage non-duplication")
        gross_checks += 1
    delta_names = [k for k in rows[-1] if k.startswith("delta_")]
    for r in rows:
        for name in delta_names:
            r.setdefault(name, 0.)
        if any(isinstance(v, float) and not math.isfinite(v) for v in r.values()):
            raise ValueError(f"Nonfinite value {key(r)}")
    if len(index) != len(rows) or len(rows) != 1440 or len(summary) != 720:
        raise ValueError("Coverage mismatch")
    products = out / "deliver"
    products.mkdir()
    for path in config["paths"]:
        write_csv(products / f"C4_Annual_{path}.csv", [r for r in rows if r["path"] == path])
    write_csv(products / "C4_C5_Decomposition.csv", summary)
    write_csv(products / "C4_Base_Comparison.csv", base_comparison)
    interaction = []
    for r in rows:
        if r["mode"] == "BOTH":
            k = key(r)
            interaction.append(dict(condition=k[0],path=k[1],year=k[2],
                 **{name:r[name]-index["INCOME",*k][name]-index["WAGE",*k][name] for name in delta_names}))
    write_csv(products / "C4_Interaction.csv", interaction)
    dump(products / "C4_Verification.json", dict(status="PASS", annual_rows=len(rows), c5_delta_rows=len(summary),
         diagnostic_as_is_max_real_gdp_error=diag_error, fixed_c5_off_max_error=fixed_c5_error,
         past_income_diagnostic_max_real_gdp_difference=income_diag_gap, income_overlap_checks=gross_checks,
         unit_index="PASS", controls="PASS",
         c5_bridge="PASS", finite_and_unique="PASS", gfs_checks=checks, c5_commit=C5,
         raw_preservation="C5 input field projection, lossless for C5; other analysis intermediates in local run"))
    preserving_traces(source, products, config)
    html_rows = [r for r in rows if r["year"] == 2055]
    fields = ("condition","path","mode","policy","real_gdp_trn","nominal_gdp_trn","nominal_wage_proxy_man",
              "consumption_real_trn","tax_revenue_trn","pb","conditional_debt","delta_real_gdp_trn","delta_pb")
    def cell(v):
        return html.escape(f"{v:,.3f}" if isinstance(v,float) else str(v))
    body = "".join("<tr>"+"".join(f"<td>{cell(r[k])}</td>" for k in fields)+"</tr>" for r in html_rows)
    heads = "".join(f'<th scope="col">{k}</th>' for k in fields)
    (products / "C4_Comparison.html").write_text(
        '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>SPE C4｜2055年比較</title><style>body{font:15px system-ui;margin:2rem;color:#142c3b}'
        'section{overflow:auto}td,th{padding:.55rem;border-bottom:1px solid #cedbe3;text-align:right;white-space:nowrap}'
        'tr:nth-child(even){background:#f0f5f8}</style><h1>SPE C4｜2055年比較</h1>'
        '<p>差分は同条件・経路のOFF比。GDP・財政は兆円、賃金は万円のモデル指標。債務は条件付き。</p>'
        '<section><table><thead><tr>'+heads+'</tr></thead><tbody>'+body+'</tbody></table></section></html>\n',
        encoding="utf-8")


def preserving_traces(source, dest, config):
    """Store each raw input column exactly as required by unchanged C5."""
    fields = {
        "SQ": "year Y desired capacity unmet coreY supply C I",
        "F": "year real_gdp_trn",
        "FT": "year coreY supply C I desired capacity unmet",
        "N3": ("year real_GDP_trn desired_real_GDP_trn supply_ceiling_real_trn unmet_demand_real_trn "
               "GDP_core_difference_trn GDP_supply_difference_trn GDP_C_difference_trn "
               "GDP_I_difference_trn GDP_other_difference_trn GDP_unmet_difference_trn")
    }
    fields = {k: v.split() for k, v in fields.items()}
    for c in config["conditions"]:
        jobs = {}
        for p in config["paths"]:
            j = {}
            for mode in MODES:
                folder = source / mode / f"{c}_{p}"
                common = json.loads((folder / "common_n3.json").read_text())
                if mode == "OFF":
                    blocks = {"SQ":common[0], "F":json.loads((folder/"f.json").read_text())[0],
                              "FT":json.loads((folder/"f/F_Runtime_Trace.json").read_text())["years"]}
                    j.update({name:[[r[k] for k in fields[name]] for r in block] for name,block in blocks.items()})
                j[mode] = [[r[k] for k in fields["N3"]] for r in common[2]]
            jobs[p] = j
        dump(dest / f"C4_C5_Traces_{c}.json", dict(fields=fields, jobs=jobs))


if __name__ == "__main__":
    import sys
    repo, out, cfg = map(Path, sys.argv[1:])
    integrate(repo.resolve(), out.resolve(), json.loads(cfg.read_text()))
