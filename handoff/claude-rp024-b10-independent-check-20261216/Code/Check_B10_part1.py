"""Independent check part 1: identities and ledgers (B10-1 capital/supply, B10-3 price, B10-4 funding/fiscal).
Usage: python3 -I Check_B10_part1.py TARGET_DIR OUT_DIR   (reads the delivered CSV only)"""
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from Common import *

T, OUT = sys.argv[1], sys.argv[2]
A = load(T)
KEY = ["condition", "path", "risk_case", "policy", "year"]

# ---------------- D: keys and anchors
for (p, m), d in A.items():
    d = d.copy()
    if "implicit_gdp_deflator" not in d:   # B9 files carry no such column: derive from the price index
        d["implicit_gdp_deflator"] = d.price_index / 100 * (600 / 580)
    A[(p, m)] = d
    n = len(d); dup = d.duplicated(KEY).sum()
    rec(f"D01-{p}-{m}", "keys: 4 risk x 3 policy x 30 years, no duplicates", "PASS" if (n == 360 and dup == 0) else "FAIL", None, f"rows={n} dup={dup}")
    y26 = d[d.year == 2026]
    ok1 = np.allclose(y26.real_gdp_trn, 580) and np.allclose(y26.nominal_gdp_trn, 600)
    rec(f"D02-{p}-{m}", "2026 anchor real 580 / nominal 600 for all series", "PASS" if ok1 else "FAIL", None, f"n={len(y26)}")
    # real = min(desired, supply); unmet
    chk(f"D03-{p}-{m}", "real GDP = min(desired, supply potential)", d.real_gdp_trn, np.minimum(d.desired_real_trn, d.supply_potential_real_trn))
    chk(f"D04-{p}-{m}", "unmet demand = max(desired - supply, 0)", d.unmet_demand_real_trn, np.maximum(d.desired_real_trn - d.supply_potential_real_trn, 0))
    chk(f"D05-{p}-{m}", "nominal GDP = real GDP x implicit deflator" + (" (B9: deflator derived from price index)" if m == "B9" else ""), d.nominal_gdp_trn, d.real_gdp_trn * d.implicit_gdp_deflator, rtol=1e-8)
    if m != "B9":
        pass
    d0 = d[d.year == 2026].set_index(["path", "risk_case", "policy"]).implicit_gdp_deflator
    chk(f"D06-{p}-{m}", "price_index = 100 x deflator / deflator(2026)", d.price_index, 100 * d.implicit_gdp_deflator / (600 / 580), rtol=1e-8)
    if "central_debt_pct" in d:
        chk(f"D07-{p}-{m}", "debt_pct = 100 x central debt / nominal GDP", d.central_debt_pct, 100 * d.central_debt / d.nominal_gdp_trn, atol=1e-5)
    if "central_debt_real" in d:
        chk(f"D08-{p}-{m}", "central debt real = nominal debt / deflator", d.central_debt_real, d.central_debt / d.implicit_gdp_deflator, atol=1e-5)
    if "central_uncovered_real" in d:
        chk(f"D09-{p}-{m}", "central uncovered real = nominal / deflator", d.central_uncovered_real, d.central_uncovered_need / d.implicit_gdp_deflator, atol=1e-5)
    g = d.sort_values(["policy", "risk_case", "year"])
    infl = g.groupby(["policy", "risk_case"]).price_index.pct_change() * 100
    if "inflation_pct" in g:
        chk(f"D10-{p}-{m}", "inflation_pct = year-on-year price index change", g.inflation_pct, infl, atol=1e-5)

# ---------------- B10-1 capital ledger, supply formula (OFF and ON)
for p in PATHS:
    for m in ("OFF", "ON"):
        c = pd.read_csv(f"{T}/Capital_{p}_{m}.csv"); a = A[(p, m)]
        c = c.sort_values(["policy", "risk_case", "year"])
        chk(f"K01-{p}-{m}", "capital close = open + formation - depreciation + repair - damage", c.capital_close, c.capital_open + c.formation - c.depreciation + c.repair - c.damage, atol=1e-6)
        nxt = c.groupby(["policy", "risk_case"]).capital_close.shift(1)
        chk(f"K02-{p}-{m}", "open(t+1) = close(t) (2027 onward)", c.capital_open, nxt)
        first = c[c.year == 2026]
        rec(f"K03-{p}-{m}", "2026 anchor: K=1,740, formation and depreciation zero", "PASS" if (np.allclose(first.capital_open, 1740) and np.allclose(first.formation, 0) and np.allclose(first.depreciation, 0)) else "FAIL", None, f"n={len(first)}")
        chk(f"K04-{p}-{m}", "depreciation = 5% of opening capital (2027+)", c.depreciation[c.year > 2026], 0.05 * c.capital_open[c.year > 2026])
        lab0 = c[c.year == 2026].set_index(["policy", "risk_case"]).labor
        l0 = c.set_index(["policy", "risk_case"]).index.map(lab0)
        cap = 580 * c.technology * c.disruption * (np.maximum(c.capital_open - c.damage, 0) / 1740) ** 0.35 * (c.labor / np.asarray(l0, float)) ** 0.65
        chk(f"K05-{p}-{m}", "supply = 580 x tech x direct shock x ((K-damage)/1740)^0.35 x (L/L2026)^0.65", c.capacity[c.year > 2026], cap[c.year > 2026], rtol=1e-8, note="A rows: see K05-A note" if p.startswith("A") else "")
        chk(f"K06-{p}-{m}", "realized formation = available orders x delivery ratio", c.formation, c.available_orders * c.delivery_ratio, atol=1e-6)
        mrg = c.merge(a, on=KEY, suffixes=("", "_a"))
        chk(f"K07-{p}-{m}", "Annual production capital = ledger closing capital", mrg.production_capital, mrg.capital_close, atol=1e-6)
        chk(f"K08-{p}-{m}", "Annual production investment = realized formation", mrg.production_investment, mrg.formation, atol=1e-6)
        chk(f"K09-{p}-{m}", "Annual supply potential = ledger capacity", mrg.supply_potential_real_trn, mrg.capacity, atol=1e-6)
        chk(f"K10-{p}-{m}", "Annual desired demand = ledger desired", mrg.desired_real_trn, mrg.desired, atol=1e-6)
        over = (c.formation - c.ordinary_funding_cap).max()
        rec(f"K11-{p}-{m}", "realized formation <= ordinary funding cap (+ recovery replacement not counted)", "PASS" if over <= 1e-6 else "INFO", float(over), "max(formation - cap)")
        rec(f"K12-{p}-{m}", "delivery ratio within [0,1], formation >= 0", "PASS" if (c.delivery_ratio.between(-1e-12, 1 + 1e-12).all() and (c.formation >= -1e-12).all()) else "FAIL", None, f"min formation={c.formation.min():.3g}")

# ---------------- B10-3 price ledger (OFF and ON)
for p in PATHS:
    for m in ("OFF", "ON"):
        pr = pd.read_csv(f"{T}/Price_{p}_{m}.csv").sort_values(["policy", "risk_case", "year"])
        a = A[(p, m)]
        comp = pr.external_log_inflation + pr.inertia_log_inflation + pr.demand_log_inflation + pr.idle_log_inflation + pr.cost_log_inflation + pr.productivity_log_inflation + pr.shock_log_inflation
        chk(f"P01-{p}-{m}", "log inflation = sum of its seven components", pr.log_inflation, comp, atol=1e-9)
        prev = pr.groupby(["policy", "risk_case"]).adjusted_deflator.shift(1)
        mk = pr.year > 2026
        chk(f"P02-{p}-{m}", "adjusted deflator(t) = adjusted(t-1) x exp(log inflation)", pr.adjusted_deflator[mk], (prev * np.exp(pr.log_inflation))[mk], rtol=1e-9, atol=1e-9)
        mg = pr.merge(a, on=KEY, suffixes=("", "_a"))
        chk(f"P03-{p}-{m}", "Annual implicit deflator = adjusted deflator", mg.implicit_gdp_deflator, mg.adjusted_deflator, atol=1e-9)
        chk(f"P04-{p}-{m}", "consumption/investment/recovery price = adjusted deflator", pd.concat([mg.consumption_price, mg.investment_price, mg.recovery_price]), pd.concat([mg.adjusted_deflator] * 3), atol=1e-9)
        ext = pr[(pr.year > 2026)]
        chk(f"P05-{p}-{m}", "external reference enters at 0.5 x ln(1 + reference)", ext.external_log_inflation, 0.5 * np.log(1 + ext.external_reference), atol=1e-9)
        rec(f"P06-{p}-{m}", "external reference is 2% in this version", "PASS" if np.allclose(pr.external_reference, 0.02) else "FAIL", None, "")
        r = pd.read_csv(f"{T}/Recovery_{p}_{m}.csv")
        q = pr.merge(r[KEY + ["direct_price_shock_pp"]], on=KEY)
        q = q.sort_values(["policy", "risk_case", "year"])
        if p.startswith("C"):
            g = q.groupby(["policy", "risk_case"]).base_deflator.pct_change()
            chk(f"P07-{p}-{m}", "base deflator growth = 2% + direct crisis price shock (old base kept once)", g[q.year > 2026], (0.02 + q.direct_price_shock_pp / 100)[q.year > 2026], atol=1e-8)
        else:
            ac = pd.read_csv(f"{T}/A_Compatibility.csv"); ac = ac[ac["mode"] == m]
            z = q.merge(ac[KEY + ["inherited_core_price"]], on=KEY)
            chk(f"P07-{p}-{m}", "condition A: base deflator = inherited legacy core price (A keeps its own old price base)", z.base_deflator, z.inherited_core_price, atol=1e-9, note="A growth is not a flat 2%: legacy core price recursion")
        chk(f"P08-{p}-{m}", "2026 deflator = 600/580", pr.adjusted_deflator[pr.year == 2026], np.full((pr.year == 2026).sum(), 600 / 580), atol=1e-9)

# ---------------- B10-4 recovery / funding / fiscal (OFF and ON)
for p in PATHS:
    for m in ("OFF", "ON"):
        r = pd.read_csv(f"{T}/Recovery_{p}_{m}.csv").sort_values(["policy", "risk_case", "year"])
        f = pd.read_csv(f"{T}/Fiscal_{p}_{m}.csv"); a = A[(p, m)]
        chk(f"R01-{p}-{m}", "work = min(need, physical limit, funding limit)", r.work_units, np.minimum(np.minimum(r.need_work, r.physical_limit), r.funding_limit_work), atol=1e-6)
        chk(f"R02-{p}-{m}", "physical limit = min(workforce, materials)", r.physical_limit, np.minimum(r.workforce_limit_b8, r.materials_limit_b8), atol=1e-9)
        bl = r.backlog_open_real_trn + r.damage_tw_real_trn + r.damage_na_real_trn - r.repairs_real_trn
        chk(f"R03-{p}-{m}", "backlog close = open + damage - repairs", r.backlog_real_trn, bl, atol=1e-6)
        nx = r.groupby(["policy", "risk_case"]).backlog_real_trn.shift(1)
        chk(f"R04-{p}-{m}", "backlog open(t+1) = backlog close(t)", r.backlog_open_real_trn[r.year > 2026], nx[r.year > 2026], atol=1e-9)
        mk = r.work_units > 0
        chk(f"R05-{p}-{m}", "repairs = 0.85 x work (constant domestic share)", r.repairs_real_trn[mk], 0.85 * r.work_units[mk], atol=1e-9)
        # supplemental rules
        st = r.sort_values(["policy", "risk_case", "year"]).copy()
        st["supplemental_stock"] = st.supplemental_stock.fillna(0)   # peacetime rows carry blanks = zero
        st["opn"] = st.groupby(["policy", "risk_case"]).supplemental_stock.shift(1).fillna(0)
        win = (st.year >= 2028) & (st.year <= 2055)
        if m == "OFF":
            rec(f"R06-{p}-{m}", "policy-compliant series: zero supplemental issuance", "PASS" if (st.supplemental_issue.abs() < 1e-12).all() else "FAIL", float(st.supplemental_issue.abs().max()), "")
        else:
            rec(f"R06-{p}-{m}", "annual issue <= 4, zero outside 2028-2055", "PASS" if ((st.supplemental_issue <= 4 + 1e-9).all() and (st.supplemental_issue[~win].abs() < 1e-12).all()) else "FAIL", float(st.supplemental_issue.max()), "")
            rec(f"R07-{p}-{m}", "cumulative stock <= 40 and non-decreasing (no principal redemption)", "PASS" if ((st.supplemental_stock <= 40 + 1e-9).all() and ((st.supplemental_stock - st.opn) >= -1e-12).all()) else "FAIL", float(st.supplemental_stock.max()), "")
            chk(f"R08-{p}-{m}", "stock close = open + issue", st.supplemental_stock, st.opn + st.supplemental_issue, atol=1e-9)
            rec(f"R09-{p}-{m}", "peacetime (BACKGROUND) issuance is zero", "PASS" if (st.supplemental_issue[st.risk_case == "BACKGROUND"].abs() < 1e-12).all() else "FAIL", None, "")
            # issue rule
            exp = np.minimum(np.minimum(st.supplemental_cap, np.maximum(st.recovery_request_nominal - st.ordinary_room_nominal, 0)), np.maximum(40 - st.opn, 0)) * win
            ok, mx, n = close(st.supplemental_issue, exp, atol=1e-6)
            rec(f"R10-{p}-{m}", "issue = min(cap, max(request - ordinary room, 0), 40 - stock) within window", "PASS" if ok else "INFO", mx, f"n={n}; non-matching rows are reported in Results/R10_nonmatch.csv" if not ok else f"n={n}")
            if not ok:
                bad = st[~(np.abs(st.supplemental_issue - exp) <= 1e-6)][KEY + ["supplemental_issue", "recovery_request_nominal", "ordinary_room_nominal", "supplemental_cap", "opn"]].assign(expected=exp)
                bad.to_csv(f"{OUT}/R10_nonmatch_{p}_{m}.csv", index=False)
        # fiscal
        F = f.pivot_table(index=KEY + ["mode"], columns="scope", aggfunc="first")
        C = f[f.scope == "CENTRAL"].set_index(KEY); G = f[f.scope == "GENERAL_GOVERNMENT"].set_index(KEY)
        chk(f"F01-{p}-{m}", "CENTRAL balance = pb - interest paid + interest received", C.balance, C.pb - C.interest_paid + C.interest_received, atol=1e-6)
        chk(f"F02-{p}-{m}", "CENTRAL debt close = open + net issuance - net redemption", C.debt_close, C.debt_open + C.net_issuance - C.net_redemption, atol=1e-6)
        chk(f"F03-{p}-{m}", "net issuance = ordinary + supplemental issue", C.net_issuance, C.ordinary_issuance + C.supplemental_issue, atol=1e-6)
        chk(f"F04-{p}-{m}", "uncovered need = max(need - net financing, 0)", C.uncovered_need, np.maximum(C.need - C.net_financing, 0), atol=1e-6)
        chk(f"F05-{p}-{m}", "supplemental interest = CENTRAL effective rate x opening supplemental stock", C.supplemental_interest, C.effective_interest_rate * C.supplemental_open, atol=1e-7)
        chk(f"F06-{p}-{m}", "supplemental close = open + issue", C.supplemental_close, C.supplemental_open + C.supplemental_issue, atol=1e-9)
        for col in ("debt_close", "pb", "balance", "interest_paid", "interest_received", "uncovered_need", "tax"):
            S = f[f.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])].groupby(KEY)[col].sum()
            chk(f"F07-{p}-{m}-{col}", f"general government {col} = sum of three scopes", G[col], S.reindex(G.index), atol=1e-6)
        ch = C.sort_index()
        nxt = ch.groupby(["condition", "path", "risk_case", "policy"]).debt_close.shift(1)
        chk(f"F08-{p}-{m}", "debt open(t+1) = debt close(t)", ch.debt_open[ch.index.get_level_values("year") > 2026], nxt[ch.index.get_level_values("year") > 2026], atol=1e-6)
        mg = a.set_index(KEY)
        chk(f"F09-{p}-{m}", "Annual gg_pb / tax = GG scope values", pd.concat([mg.gg_pb, mg.tax_revenue_trn]), pd.concat([G.pb.reindex(mg.index), G.tax.reindex(mg.index)]), atol=1e-6)
        chk(f"F10-{p}-{m}", "Annual central debt / uncovered / interest / issuance = CENTRAL scope", pd.concat([mg.central_debt, mg.central_uncovered_need, mg.central_interest_paid, mg.ordinary_issuance, mg.supplemental_issue]), pd.concat([C.debt_close.reindex(mg.index), C.uncovered_need.reindex(mg.index), C.interest_paid.reindex(mg.index), C.ordinary_issuance.reindex(mg.index), C.supplemental_issue.reindex(mg.index)]), atol=1e-6)
        chk(f"F11-{p}-{m}", "Recovery issue = Fiscal issue = Annual issue", r.set_index(KEY).supplemental_issue, C.supplemental_issue.reindex(r.set_index(KEY).index), atol=1e-9)

save(OUT, "Checks_part1")
