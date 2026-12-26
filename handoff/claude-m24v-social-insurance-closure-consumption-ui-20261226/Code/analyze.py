"""M24v tables.  analyze.py RUNS   (from the delivery root).  Python -I -B.  Trillion yen, nominal unless stated.
Missing items are left empty (never filled with zero)."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = [v for v in csv.DictReader(open("Config/Cases.csv", encoding="utf-8")) if v["profile"] != "G"]
S = ("PEN", "MED", "LTC", "OTH"); NAMES = ["SS_" + s for s in S]
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
def save(t, name): t.to_csv(f"Data/{name}_M24v.csv", index=False, float_format="%.10g"); print(name, len(t))


def annual(c):
    """One row per year, 2027-2055, from the run's own output files."""
    k = rd(c, "Kernel_ON_Annual").set_index("year").reindex(Y)
    vm = rd(c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    L = rd(c, "ledger"); L = L[L.year >= 2027]
    by = lambda d, f="accrued": d.groupby("year")[f].sum().reindex(Y).fillna(0.0)   # an absent ledger line is a true zero
    si = L[L.payee.isin(NAMES)]; so = L[L.payer.isin(NAMES)]
    s = rd(c, "Public_SS_Annual"); s = s[(s.year >= 2027) & (s.scheme != "UNID")]
    sy = s.groupby("year")
    pen = s[s.scheme == "PEN"].set_index("year").reindex(Y)
    q = rd(c, "Pension_Draw_Annual").set_index("year").reindex(Y)
    g = rd(c, "Native_Government_Scopes")
    sc = lambda n: g[g.scope == n].set_index("year").reindex(Y)
    cen, loc = sc("CENTRAL"), sc("LOCAL")
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year").reindex(Y)
    ex = rd(c, "External_Finance_Annual").set_index("year").reindex(Y)
    cf = rd(c, "Corporate_Funding_Plan").set_index("year").reindex(Y)
    rp = rd(c, "repayments"); rp = rp[(rp.payer == "ROW") & (rp.year >= 2027)]
    it = rd(c, "Iterations")
    res = [x for x in it if x.endswith("_residual")]
    last = it.groupby("year").tail(1).set_index("year").reindex(Y)
    main = it[it.phase.isna()] if "phase" in it else it
    b = rd(c, "SS_Burden_Annual").set_index("year").reindex(Y) if os.path.exists(f"{R}/X_{c}/SS_Burden_Annual.csv") else None
    opt = lambda name: b[name] if b is not None and name in b else None
    burden_sum = lambda stem: sum(b[stem + k] for k in S) if b is not None else None
    bs = rd(c, "Balance_Sheets"); nfc_dep = bs[(bs.sector == "NFC") & (bs.instrument == "DEP")].set_index("year").close_asset.reindex(Y)
    wg = L[(L["item"] == "wage") & (L.payer == "NFC")]
    t = dict(
        nfc_deposit=nfc_dep, nfc_wage_unpaid=by(wg) - by(wg, "paid"),
        real_gdp=vm.real_gdp_constant_price, nominal_gdp=k.gdp_nominal,
        household_consumption=k.HH_consumption, market_consumption=vm.market_consumption_nominal,
        consumption_target=vm.money_target, consumption_unmet=vm.unmet_nominal,
        household_disposable_income=k.HH_disposable, household_deposit=k.DEP_HH,
        business_investment=k.NFC_capex, firm_investment_order=k.I_firm, supply_ration_scale=k.RAT_scale,
        exports=k.X, imports=k.M, government_cash_demand=k.G_cash,
        income_tax=by(L[(L["item"] == "income_tax") & (L.payee == "GOV")]),
        corporate_tax=by(L[(L["item"] == "corporate_tax") & (L.payee == "GOV")]),
        consumption_tax=by(L[L["item"].isin(["consumption_tax", "import_consumption_tax"]) & (L.payee == "GOV")]),
        tax_all_to_government=by(L[L["item"].isin(["income_tax", "corporate_tax", "consumption_tax", "import_consumption_tax", "other_production_tax"]) & (L.payee == "GOV")]),
        premium_household=by(si[(si.payer == "HH") & (si["item"] == "household_contribution")]),
        premium_employer=by(si[si["item"] == "employer_contribution"]),
        premium_paid_current=by(si[si["item"].isin(["household_contribution", "employer_contribution"])], "paid"),
        employer_change_borne_by_firms=opt("employer_firm_borne"),
        patient_charge=by(L[L["item"] == "patient_charge_within_consumption"]),
        patient_charge_extra=opt("patient_extra"),
        premium_relief=opt("relief"),
        benefit_cash=by(so[so["item"] == "ss_cash_benefits"]),
        benefit_market_inkind=by(so[so["item"].str.startswith("ss_inkind_market")]),
        benefit_medical_care=by(so[so.payer.isin(["SS_MED", "SS_LTC"]) & (so["item"] != "gg_interest_paid")]),
        benefit_pension=by(so[(so.payer == "SS_PEN") & (so["item"] == "ss_cash_benefits")]),
        benefit_total=by(so[so["item"] != "gg_interest_paid"]),
        public_funding=by(L[(L["item"] == "gov_to_ss_transfer") & L.payee.isin(NAMES)]),
        revision_PEN=opt("revision_total_PEN"), revision_MED=opt("revision_total_MED"),
        revision_LTC=opt("revision_total_LTC"), revision_OTH=opt("revision_total_OTH"),
        revision_household=burden_sum("household_change_"), revision_employer=burden_sum("employer_change_"),
        revision_treasury=burden_sum("treasury_change_"),
        fund_deposits=sy.deposit_close.sum().reindex(Y), fund_identified_reserve=sy.identified_reserve.sum().reindex(Y),
        pension_bond_pool=q.pool_close, pension_bond_sale=q.draw,
        fund_unpaid=sy.unpaid_close.sum().reindex(Y), fund_new_unpaid=sy.new_unpaid.sum().reindex(Y),
        pension_unpaid=pen.unpaid_close,
        med_ltc_unpaid=s[s.scheme.isin(["MED", "LTC"])].groupby("year").unpaid_close.sum().reindex(Y),
        government_debt=cen.debt_close + loc.debt_close, government_unpaid=pool.payables_close,
        government_new_bonds=cen.net_issuance,
        row_recovery_to_nfc=ex.export_old_recovery, row_old_claims_paid_total=by(rp, "paid"),
        row_export_unpaid_new=ex.export_new_unpaid, row_export_claims_close=ex.closing_export_claim,
        nfc_operating_cash=cf.operating_cash, nfc_usable_new_loan=cf.get("usable_new_approval"),
        nfc_investment_self_funds=cf.investment_self_funds, nfc_opening_discretionary=cf.opening_discretionary,
        iterations=main.groupby("year").iteration.max().reindex(Y), max_residual=last[res].abs().max(axis=1),
    )
    return pd.DataFrame({k_: (v if v is not None else float("nan")) for k_, v in t.items()}, index=pd.Index(Y, name="year"))


FLOW = """real_gdp nominal_gdp household_consumption market_consumption household_disposable_income business_investment
firm_investment_order exports imports income_tax corporate_tax tax_all_to_government premium_household premium_employer
consumption_tax employer_change_borne_by_firms patient_charge patient_charge_extra premium_relief benefit_cash benefit_market_inkind
benefit_medical_care benefit_pension benefit_total public_funding revision_household revision_employer revision_treasury
pension_bond_sale fund_new_unpaid government_new_bonds nfc_wage_unpaid row_recovery_to_nfc row_old_claims_paid_total consumption_unmet""".split()
STOCK = """fund_unpaid pension_unpaid med_ltc_unpaid fund_deposits pension_bond_pool government_debt government_unpaid
household_deposit row_export_claims_close nfc_deposit""".split()
A = {}
for v in CASES:
    A[v["case"]] = annual(v["case"])
H = pd.concat([t.reset_index().assign(case=v["case"], policy=v["policy"], profile=v["profile"], inkind=v["inkind"], pension=v["pension"] or "none")
               for v, t in ((v, A[v["case"]]) for v in CASES)])
H = H[["case", "policy", "profile", "inkind", "pension", "year"] + [c for c in A[CASES[0]["case"]].columns]]
save(H, "Annual_Comparison")


def cumulative(t):
    r = {f + "_sum": t[f].sum(min_count=1) for f in FLOW}
    r.update({f + "_2055": t[f].loc[2055] for f in STOCK})
    return r


C = pd.DataFrame([dict(case=v["case"], policy=v["policy"], profile=v["profile"], inkind=v["inkind"], pension=v["pension"] or "none",
                       **cumulative(A[v["case"]])) for v in CASES])
save(C, "Comparison_Cumulative")

# existing-order controls reuse the M24u fixed runs (same switches, no pro-rata, no M24v switch)
OLD = {c: annual(c) for c in ("URPQ", "WRPF", "WRPN")}
save(pd.DataFrame([dict(case=c, policy=p, **cumulative(OLD[c])) for c, p in (("URPQ", "SQ"), ("WRPF", "F"), ("WRPN", "N3"))]), "Control_M24u_Cumulative")
save(pd.concat([OLD[c].reset_index().assign(case=c, policy=p) for c, p in (("URPQ", "SQ"), ("WRPF", "F"), ("WRPN", "N3"))]), "Control_M24u_Annual")

D = []
def pair(name, a, b, A_=None, B_=None):
    x = cumulative((A_ or A)[a]); y = cumulative((B_ or A)[b])
    D.append(dict(contribution=name, case=a, minus=b, **{k_: x[k_] - y[k_] for k_ in x}))
for i in "RG":
    for p in "QFN":
        for m in "ABC":
            for n, label in (("C", "CASH"), ("A", "ACCR")):
                if m == "A":
                    pair(f"pension_revision_{label}_{i}_{p}", f"A{p}{i}{n}", f"A{p}{i}0")
                if m == "B":
                    pair(f"employer_borne_by_firm_{label}_{i}_{p}", f"B{p}{i}{n}", f"A{p}{i}{n}")
                if m == "C":
                    pair(f"treasury30_{label}_{i}_{p}", f"C{p}{i}{n}", f"A{p}{i}{n}")
        for n in "0CA":
            pair(f"full_premium_revision_vs_fixed_{i}{n}_{p}", f"A{p}{i}{n}", f"T{p}{i}0") if n == "0" else None
for p in "QFN":
    for n in "0CA":
        pair(f"inkind_GRW_minus_REL_A_{n}_{p}", f"A{p}G{n}", f"A{p}R{n}")
pair("row_alloc_prorata_minus_name_order_Q", "AQR0", "URPQ", B_=OLD)
for p in "FN":
    pair(f"row_alloc_prorata_minus_name_order_{p}", f"A{p}R0", f"K{p}R0")
    pair(f"copay_base_REL_vs_M24u_name_order_{p}", f"K{p}R0", f"WRP{p}", B_=OLD)
save(pd.DataFrame(D), "Contribution_Decomposition")

# policy differences year by year against the SQ of the same variant
P = []
VAR = sorted({(v["profile"], v["inkind"], v["pension"]) for v in CASES if v["profile"] in "ABCT"})
tag = {"": "0", "CASH": "C", "ACCR": "A"}
inv = {"REL": "R", "GRW": "G"}
for m, ink, pen in VAR:
    base = A[f"{m}Q{inv[ink]}{tag[pen]}"]
    for pol, p in (("F", "F"), ("N3", "N")):
        d = (A[f"{m}{p}{inv[ink]}{tag[pen]}"] - base).reset_index()
        d.insert(0, "profile", m); d.insert(1, "inkind", ink); d.insert(2, "pension", pen or "none"); d.insert(3, "policy_minus_SQ", pol)
        P.append(d)
save(pd.concat(P), "Policy_Difference_Annual")

# consumption around 2033 / 2036: demand, rationing, investment shift, funding, recovery order, prices, convergence
E = []
for c, label in (("URPQ", "name_order"), ("AQR0", "pro_rata"), ("PBXQ", "name_order_all_SS_off"), ("DXQ", "name_order_ROW_capacity_OFF")):
    if not os.path.exists(f"{R}/X_{c}"):
        continue
    k = rd(c, "Kernel_ON_Annual").set_index("year"); vm = rd(c, "Volume_Measure_Annual").set_index("year")
    cf = rd(c, "Corporate_Funding_Plan").set_index("year"); ex = rd(c, "External_Finance_Annual").set_index("year")
    rp = rd(c, "repayments"); rp = rp[rp.payer == "ROW"]
    paid = rp.groupby(["year", "payee"]).paid.sum().unstack().fillna(0.0)
    it = rd(c, "Iterations"); main = it[it.phase.isna()] if "phase" in it else it
    res = [x for x in it if x.endswith("_residual")]; last = it.groupby("year").tail(1).set_index("year")
    cr = rd(c, "Credit_Annual").set_index("year")
    for y in range(2030, 2040):
        r = dict(case=c, order=label, year=y,
                 consumption_target=vm.money_target[y], market_consumption=vm.market_consumption_nominal[y], unmet=vm.unmet_nominal[y],
                 price_core=k.native_core_deflator[y], consumption_volume=vm.market_consumption_nominal[y] / k.native_core_deflator[y],
                 real_gdp=vm.real_gdp_constant_price[y], capacity=k.capacity[y], ration_scale=k.RAT_scale[y],
                 business_investment=k.NFC_capex[y], firm_investment=k.I_firm[y], investment_funding=k.F_fund[y], investment_unfunded=k.F_unfunded[y],
                 exports=k.X[y], government_cash_demand=k.G_cash[y],
                 nfc_operating_cash=cf.operating_cash[y], nfc_expected_operating_cash=cf.expected_operating_cash_lagged[y],
                 nfc_opening_discretionary=cf.opening_discretionary[y], nfc_credit_request=cf.credit_request[y], nfc_usable_new_approval=cf.usable_new_approval[y],
                 row_paid_total=paid.loc[y].sum(), row_paid_to_nfc=paid.get("NFC", pd.Series(0.0, index=paid.index))[y],
                 row_paid_to_clr=paid.get("CLR", pd.Series(0.0, index=paid.index))[y],
                 nfc_export_recovery=ex.export_old_recovery[y],
                 household_disposable=k.HH_disposable[y], household_deposit=k.DEP_HH[y],
                 iterations=main.groupby("year").iteration.max()[y], max_residual=float(last.loc[y, res].abs().max()))
        for col in cr.columns:
            if col in ("binding", "rejected"):
                r["credit_" + col] = cr[col][y]
        E.append(r)
E = pd.DataFrame(E); save(E, "Consumption_Trace_2033_2036")
# expenditure contributions to the year-on-year jump (model expenditure items)
J = []
items = ["HH_market_consumption", "I_firm", "X", "M", "G_cash", "I_gg", "I_npish", "HH_housing_inv", "C_npish", "owner_service", "G_noncash_cfc"]
for c in ("URPQ", "AQR0", "PBXQ"):
    k = rd(c, "Kernel_ON_Annual").set_index("year")
    for y in (2033, 2034, 2036, 2037):
        r = dict(case=c, year=y, gdp_expenditure_change=k.gdp_expenditure_side[y] - k.gdp_expenditure_side[y - 1])
        r.update({"d_" + i: k[i][y] - k[i][y - 1] for i in items if i in k})
        J.append(r)
save(pd.DataFrame(J), "Consumption_Jump_Contribution")
# oscillation size by case (mean absolute year-on-year change, 2028-2055)
O = []
for c, t in list(A.items()) + [("URPQ", OLD["URPQ"]), ("WRPF", OLD["WRPF"]), ("WRPN", OLD["WRPN"])]:
    d = t.loc[2028:2055, ["market_consumption", "firm_investment_order", "exports", "row_recovery_to_nfc", "row_old_claims_paid_total"]].diff().abs().mean()
    O.append(dict(case=c, **{"mean_abs_change_" + k_: v for k_, v in d.items()}))
save(pd.DataFrame(O), "Oscillation_By_Case")

# premiums by payer, scheme and year
M = []
for v in CASES:
    c = v["case"]; L = rd(c, "ledger"); L = L[(L.year >= 2027) & L.payee.isin(NAMES) & L["item"].isin(["household_contribution", "employer_contribution", "gov_to_ss_transfer"])]
    z = L.groupby(["year", "payee", "item"])[["accrued", "paid"]].sum().reset_index(); z.insert(0, "case", c); M.append(z)
save(pd.concat(M), "Premium_By_Payer_Scheme")
# scheme tracking
T = []
for v in CASES:
    c = v["case"]; s = rd(c, "Public_SS_Annual"); s = s[s.scheme != "UNID"]
    cols = ["scheme", "year", "deposit_close", "cash_received", "cash_paid", "financing_existing", "unpaid_open", "new_unpaid", "old_repaid", "unpaid_close",
            "household_contributions_accrued", "enterprise_employer_accrued", "government_employer_accrued", "government_transfers_accrued",
            "investment_income_accrued", "cash_benefits_accrued", "in_kind_accrued"]
    x = s[[c_ for c_ in cols if c_ in s]].copy(); x.insert(0, "case", c); T.append(x)
save(pd.concat(T), "Scheme_Annual_Tracking")
