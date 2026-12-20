"""Performance-accrual closure diagnostics on fixed outputs (0e2b0204 / ee3748d3). No model re-run. Static estimates are labelled as such.
usage: analyze.py <inputs_dir> <out_dir>. Declared tolerance for arithmetic identities / re-derivations: 1e-9 (never loosened)."""
import sys, os, csv, math, glob, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import rows, num, path
from fulfilment import allocate_supply, wedge_views, tax_by_source, flow_class, gdp_from_deliveries
from trade_credit import Terms, settle_order
INP, OUT = sys.argv[1], sys.argv[2]; TOL = 1e-9
def wcsv(name, head, data):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(data)
def r6(x): return "" if (x is None or x != x or x in (float("inf"), float("-inf"))) else round(x, 6)
CH = []
def chk(n, s, v, tol="", note=""): CH.append([n, s, v, tol, note])
def txt(tag, rel): return open(path(INP, tag, rel), encoding="utf-8").read()
AC = rows(INP, "w0e2b", "Results/Annual_Cases.csv")
S = {c: {int(r["year"]): r for r in AC if r["case"] == c} for c in set(r["case"] for r in AC)}
def f(c, y, k): return num(S[c][y][k]) if y in S[c] else float("nan")
B = {int(r["year"]): r for r in rows(INP, "wee37", "Results/SQ_C1_Annual.csv")}
chk("0e2b case table (final committed year)", "INFO", "; ".join(f"{c}: {max(S[c])}" for c in sorted(S)), "", "MAIN/REPEAT 2052, C2 2051, LATE/CONTRACT 2055 (30 years), BRACKET2 2051..., D1/D5/D30 2048; per fixed Checks.csv")
# ---------- A. invoice-level independent re-derivation ----------
INV = {c: rows(INP, "w0e2b", f"Results/{c}_Invoice_Recognition.csv") for c in ("MAIN", "LATE", "CONTRACT")}
ra = []
for c, R in INV.items():
    md = mc = mu = mq = 0.0; rs = 0
    for r in R:
        el = r["terms"] == "DIAGNOSTIC"
        t = Terms(status=r["terms"], seller_consents=r["seller_consents"] == "True", risk_ok=el, credit_limit=num(r["cap"]), open_credit=num(r["opening_and_prior_use"]), sector_class="PRIVATE" if el else "PUBLIC")
        x = settle_order(num(r["order"]), num(r["cash"]) + num(r["cash_unused"]), num(r["order"]), t)
        md = max(md, abs(x["credit"] - num(r["credit"]))); mu = max(mu, abs(x["undelivered"] - num(r["undelivered"]))); mq = max(mq, abs(x["unidentified_deferral"] - num(r["unidentified_deferral"])))
        mc = max(mc, abs(num(r["order"]) - num(r["cash"]) - num(r["credit"]) - num(r["undelivered"])))
        rs += x["reason"] != r["reason"]
    ra.append([c, len(R), r6(md), r6(mu), r6(mq), r6(mc), rs])
    chk(f"{c}: invoice classification re-derived with the Claude pure function (credit / undelivered / unidentified max diff; reason mismatches)", "PASS" if max(md, mu, mq, mc) < TOL and rs == 0 else "FAIL", f"{len(R)} invoices; {md:.2e} / {mu:.2e} / {mq:.2e}; reasons {rs}", TOL, "independent re-derivation of the Work's invoice split; conservation order = cash + credit + undelivered max diff %.1e" % mc)
wcsv("Invoice_Rederivation.csv", ["case", "invoices", "max_credit_diff", "max_undelivered_diff", "max_unidentified_diff", "max_conservation_residual", "reason_mismatches"], ra)
items = set(r["item"].removesuffix("_import_content") for R in INV.values() for r in R)
chk("invoice items are all purchase flows (transfers, wages, interest, taxes, old-debt collection never enter the wedge)", "PASS" if all(flow_class(i) == "PURCHASE" for i in items) else "FAIL", f"{len(items)} item names", "", "government transfers are non-purchases by design (tests F7)")
chk("supply_short in all invoices (supply room passed to settle_order equals the order)", "INFO", f"sum {sum(num(r['supply_short']) for R in INV.values() for r in R):.3g}", "", "NativeTrade.settle calls settle_order(order, paid, order, terms): the invoice-level supply argument is never binding; supply is handled only in the aggregate trial. Supply reallocation by priority/backing is therefore not preserved at invoice level (fulfilment.allocate_supply provides it)")
# ---------- B. composition of the wedge ----------
def group(r):
    if r["terms"] == "DIAGNOSTIC": return "PRIVATE_IDENTIFIED"
    return {"GOV": "GOV", "ROW": "ROW", "NPISH": "NPISH_OR_OTHER", "HH": "HH", "NFC": "NFC", "FIN": "FIN"}.get(r["payer"], "SS" if r["payer"].startswith("SS") else "OTHER")
comp = []; per = collections.defaultdict(lambda: collections.defaultdict(float))
for c in ("MAIN", "LATE"):
    for r in INV[c]:
        y = int(r["year"]); a = per[(c, y)]
        for k in ("order", "cash", "credit", "undelivered", "unidentified_deferral"): a[k] += num(r[k])
        a["u_" + group(r)] += num(r["undelivered"]); 
        if r["payee"] == "NFC": a["undel_to_NFC"] += num(r["undelivered"])
        if r["payee"] == "ROW": a["undel_to_ROW"] += num(r["undelivered"])
for (c, y), a in sorted(per.items()):
    if c == "MAIN" and y >= 2053: continue
    comp.append([c, y, r6(a["order"]), r6(a["cash"]), r6(a["credit"]), r6(a["undelivered"]), r6(a["unidentified_deferral"]), r6(a["undelivered"] - a["unidentified_deferral"]), r6(a["unidentified_deferral"] / a["undelivered"] if a["undelivered"] else float("nan")),
                 r6(a["u_GOV"]), r6(sum(v for k, v in a.items() if k.startswith("u_SS"))), r6(a["u_PRIVATE_IDENTIFIED"]), r6(a["undel_to_NFC"]), r6(a["undel_to_ROW"])])
wcsv("Wedge_Composition.csv", ["case", "year", "orders", "cash", "credit", "undelivered", "unidentified_deferral", "identified_undelivered", "unidentified_share", "undelivered_GOV_payer", "undelivered_SS_payers", "undelivered_private_identified", "undelivered_to_NFC_payee", "undelivered_to_ROW_payee"], comp)
C = {(r[0], r[1]): r for r in comp}
for y in (2027, 2049, 2052):
    r = C[("MAIN", y)]; chk(f"MAIN {y}: undelivered / unidentified deferral / identified undelivered / credit", "INFO", f"{r[5]:.3f} / {r[6]:.3f} / {r[7]:.3f} / {r[4]:.3f}", "", f"unidentified share {r[8]:.3f}")
r = C[("LATE", 2055)]; chk("LATE 2055: undelivered / unidentified / identified / credit", "INFO", f"{r[5]:.3f} / {r[6]:.3f} / {r[7]:.3f} / {r[4]:.4f}", "", f"unidentified share {r[8]:.3f}: the wedge is mostly unpaid public (GOV/SS) purchase invoices whose terms are unidentified, not private unfulfilled orders")
# ---------- C. GDP gap vs wedge (amplification) ----------
ga = []
for c in ("MAIN", "LATE", "C2", "CONTRACT"):
    for y in sorted(S[c]):
        if y < 2045: continue
        d = f(c, y, "gdp_nominal") / f(c, y, "real_gdp"); gap = (f(c, y, "capacity") - f(c, y, "real_gdp")) * d
        W = f(c, y, "undelivered"); Wid = W - f(c, y, "unidentified_deferral")
        ga.append([c, y, r6(f(c, y, "real_gdp") / f(c, y, "capacity")), r6(f(c, y, "desired_real") / f(c, y, "capacity")), r6(gap), r6(W), r6(Wid), r6(gap / W if W else float("nan")), r6(f(c, y, "formation_real"))])
wcsv("GDP_Gap_vs_Wedge.csv", ["case", "year", "real_gdp_over_capacity", "desired_real_over_capacity", "capacity_gap_nominal", "wedge_legacy_undelivered", "wedge_identified_only", "gap_over_wedge", "formation_real"], ga)
G = {(r[0], r[1]): r for r in ga}
chk("C1 (MAIN) real GDP / capacity: 2048, 2049, 2050, 2052; LATE 2055", "INFO", f"{f('MAIN',2048,'real_gdp')/f('MAIN',2048,'capacity'):.3f}, {G[('MAIN',2049)][2]:.3f}, {G[('MAIN',2050)][2]:.3f}, {G[('MAIN',2052)][2]:.3f}; {G[('LATE',2055)][2]:.3f}", "", "in the cash-delivery closure the C1 economy leaves the capacity branch in 2049 and GDP stays 10-13% below capacity; the fixed conventional closure has GDP = capacity in every year")
chk("capacity gap (nominal) / legacy wedge: C1 2049, 2050, 2052, 2055", "INFO", f"{G[('MAIN',2049)][7]:.2f}, {G[('MAIN',2050)][7]:.2f}, {G[('MAIN',2052)][7]:.2f}, {G[('LATE',2055)][7]:.2f}", "", "first year the gap equals the wedge (identity at the kink); later the gap is 1.4-3.8x the wedge: the wedge moves the economy to the demand branch and income/consumption feedback enlarges it")
chk("identified-only wedge share of the capacity gap: C1 2049 / 2052 / 2055", "INFO", f"{G[('MAIN',2049)][6]/G[('MAIN',2049)][4]:.3f} / {G[('MAIN',2052)][6]/G[('MAIN',2052)][4]:.3f} / {G[('LATE',2055)][6]/G[('LATE',2055)][4]:.3f}", "", "only this part is a genuine unfulfilled order; the rest is unidentified-terms public invoices that the closure removes from GDP although the obligation stays in the books (AP_GOV)")
# ---------- D. representative years, before / after ----------
rep = []
for y in (2027, 2040, 2048, 2049, 2052, 2053, 2055):
    for c in ("CONVENTIONAL_ee37", "MAIN", "LATE", "C2"):
        if c == "CONVENTIONAL_ee37":
            r = B[y]; g = lambda k: num(r.get(k, "")); vals = [g("gdp_nominal"), g("real_gdp"), g("capacity"), g("formation_real"), g("nominal_tax"), g("AP_GOV"), float("nan"), float("nan")]
        else:
            if y not in S[c]: continue
            vals = [f(c, y, "gdp_nominal"), f(c, y, "real_gdp"), f(c, y, "capacity"), f(c, y, "formation_real"), f(c, y, "nominal_tax"), f(c, y, "AP_GOV"), f(c, y, "undelivered"), f(c, y, "unidentified_deferral")]
        rep.append([y, c] + [r6(v) for v in vals])
wcsv("Representative_Years.csv", ["year", "closure", "gdp_nominal", "real_gdp", "capacity", "formation_real", "nominal_tax", "AP_GOV", "undelivered_wedge", "unidentified_deferral"], rep)
chk("static comparison of closures: nominal tax 2055 conventional vs LATE", "INFO", f"{num(B[2055]['nominal_tax']):.2f} vs {f('LATE',2055,'nominal_tax'):.2f}", "", "difference between two closures of the same SQ state, not a policy effect and not an endogenous-effect claim")
chk("formation_real 2055 conventional vs LATE", "INFO", f"{num(B[2055]['formation_real']):.2f} vs {f('LATE',2055,'formation_real'):.2f}", "", "capital formation falls with the demand-branch GDP")
# ---------- E. ledger / tax-source connection audit (static, text based) ----------
P0 = txt("w0e2b", "Code/AgentYear.patch") + txt("w0e2b", "Code/Contingent/AgentYear.patch"); P1 = txt("wee37", "Code/AgentYear.patch"); NT = txt("w0e2b", "Code/NativeTrade.py")
def cnt(p, s): return len(re.findall(re.escape(s), p))
aud = [
 ["expenditure-side GDP", 'expenditure -= losses["domestic_orders"]', cnt(P1, 'expenditure -= losses["domestic_orders"]') + cnt(P0, 'expenditure -= losses["domestic_orders"]'), "CONNECTED (wedge = all undelivered orders to NFC, including unidentified public invoices)"],
 ["household consumption (consumption-tax base)", 'consumption_target -= losses["household_orders"]', cnt(P1, 'losses["household_orders"]'), "CONNECTED (household orders only; HH purchases are almost always cash-fulfilled)"],
 ["capital formation / next-year capital and capacity", 'invest -= losses["capital_orders"] / d', cnt(P1, 'losses["capital_orders"]'), "CONNECTED (all undelivered capex orders to NFC, including GOV capex with unidentified terms)"],
 ["firm sales / intermediate inputs / value added / profit", "NFC_os|tprod|corp|profit", cnt(P1 + P0, "NFC_os") + cnt(P1 + P0, "tprod") + cnt(P1 + P0, "corp") + cnt(P1 + P0, "profit"), "NOT CONNECTED in the delivered diffs (no hunk touches firm accrual, operating surplus or profit; static estimate, base code not in fixed inputs)"],
 ["corporate tax base (profit)", "NFC_corp_tax", cnt(P1 + P0, "NFC_corp_tax"), "NOT CONNECTED (static estimate)"],
 ["production/import taxes (tprod, incl. consumption tax on non-household purchases)", "tprod", cnt(P1 + P0, "tprod"), "NOT CONNECTED beyond household consumption (static estimate)"],
 ["income tax / social contributions (wage-based)", "HH_income_tax|HH_soc_contr", cnt(P1 + P0, "HH_income_tax") + cnt(P1 + P0, "HH_soc_contr"), "NOT CONNECTED; wage bill follows GDP only via the existing trial"],
 ["government/SS purchase invoices (payer GOV, SS_*)", 'eligible = payer in PRIVATE_BUYERS', cnt(NT, "PRIVATE_BUYERS"), "TERMS_UNIDENTIFIED: excluded from private credit; yet their unpaid part enters the wedge and the books keep AP_GOV (inconsistent treatment)"],
 ["ROW-payee invoices (import content)", 'if payee=="NFC"', cnt(NT, 'if payee=="NFC"'), "excluded from the domestic wedge; unpaid import-content invoices remain obligations"],
 ["transfers, wages, interest, old-debt collection", "PURCHASES membership", 1, "NON_PURCHASE: outside the wedge (verified on every invoice item)"],
 ["old-debt collection", "gdp_from_old_cash", cnt(txt("w0e2b", "Code/NativeTrade.py"), "gdp_from_old_cash=0."), "CONNECTED as zero GDP contribution"],
 ["supply allocation at invoice level", "settle_order(order,paid,order,terms)", cnt(NT, "settle_order(order,paid,order,terms)"), "NOT PRESERVED: supply room = order; aggregate trial only"]]
wcsv("Connection_Audit.csv", ["component", "evidence_pattern", "occurrences_in_fixed_code_text", "status"], aud)
for a in aud: chk("connection audit: " + a[0], "INFO", f"{a[2]} occurrences", "", a[3])
# ---------- F. tax at stake (static scale, explicit assumption) ----------
a26 = B[2026]; T26 = {"tprod": num(a26["tprod"]), "NFC_corp_tax": num(a26["NFC_corp_tax"]), "HH_income_tax": num(a26["HH_income_tax"]), "HH_soc_contr": num(a26["HH_soc_contr"]), "subs": num(a26["subs"])}
chk("tax sources enumerated at the 2026 anchor (trn)", "INFO", "; ".join(f"{k} {v:.3f}" for k, v in T26.items()), "", "only the anchor year is itemised in fixed outputs; later years carry only nominal_tax")
dep = {"tprod": True, "NFC_corp_tax": True, "HH_income_tax": False, "HH_soc_contr": False}   # fulfilment-dependent bases: product value / profit; wage-based bases classified as independent here only for the first-order bound
tx = []
for c, y in (("MAIN", 2049), ("MAIN", 2052), ("LATE", 2055)):
    E = f(c, y, "gdp_nominal"); sc = E / 600.0
    Wl, Wi = f(c, y, "undelivered"), f(c, y, "undelivered") - f(c, y, "unidentified_deferral")
    for nm, W in (("legacy", Wl), ("identified_only", Wi)):
        share = 1 - W / E
        res = tax_by_source([(k, v * sc, 1.0, dep[k]) for k, v in T26.items() if k in dep], share, {})
        loss = sum(x["accrued"] for x in res) - sum(v * sc for k, v in T26.items() if k in dep)
        tx.append([c, y, nm, r6(W), r6(share), r6(-loss)])
wcsv("Tax_At_Stake.csv", ["case", "year", "wedge_view", "wedge", "delivered_share", "dependent_tax_at_stake_nominal"], tx)
for r in tx: chk(f"tax at stake (static scale) {r[0]} {r[1]} {r[2]}", "INFO", f"{r[5]:.3f}", "", "assumes 2026-anchor tax levels scaled with nominal GDP and proportional pass-through of the wedge into product-value and profit bases; wage-based taxes held independent; a scale, not a revenue effect")
# ---------- G. supply reallocation illustration ----------
sr = []
for c, y in (("MAIN", 2049), ("MAIN", 2052), ("LATE", 2055)):
    d = f(c, y, "gdp_nominal") / f(c, y, "real_gdp"); cap_nom = f(c, y, "capacity") * d
    lat = (1 - num(B[y]["import_leak_share"])) * (num(B[y]["RAT_unrealised_C_hh"]) + num(B[y]["RAT_unrealised_I_hh"]) + num(B[y]["RAT_unrealised_I_firm"]))
    Wid = f(c, y, "undelivered") - f(c, y, "unidentified_deferral"); uni = f(c, y, "unidentified_deferral")
    deliv = f(c, y, "gdp_nominal")
    for phi in (0.0, 0.5, 1.0):
        orders = [dict(id="delivered", amount=deliv, backed=deliv, status="IDENTIFIED"), dict(id="rationed_cash_backed", amount=lat, backed=phi * lat, status="IDENTIFIED"),
                  dict(id="identified_unfulfilled", amount=Wid, backed=0.0, status="IDENTIFIED"), dict(id="unidentified_public", amount=uni, backed=0.0, status="UNIDENTIFIED")]
        a = allocate_supply(orders, cap_nom); x = {o["id"]: o for o in a["orders"]}
        sr.append([c, y, phi, r6(cap_nom), r6(lat), r6(a["delivered_total"]), r6(a["delivered_total"] / cap_nom), r6(x["rationed_cash_backed"]["delivered"]), r6(x["unidentified_public"]["unidentified"]), r6(a["supply_unused"])])
wcsv("Supply_Reallocation_Diagnostic.csv", ["case", "year", "cash_backed_fraction_of_rationed_demand_(diagnostic)", "capacity_nominal", "latent_excess_demand_nominal_(static, conventional state)", "delivered_total", "delivered_over_capacity", "rationed_demand_absorbed", "unidentified_public_kept_separate", "supply_unused"], sr)
chk("reallocation diagnostic: delivered/capacity with cash-backed fraction 0 / 0.5 / 1 (C1 2049)", "INFO", " / ".join(str(r[6]) for r in sr[:3]), "", "the cash-backed fraction of rationed demand is unobserved (diagnostic grid, not calibrated); static use of the conventional-state latent excess; with phi >= ~0.5 the identified wedge is absorbed and delivered output returns to capacity. This is a static allocation, not an endogenous policy effect")
# ---------- H. C2 2052 stop ----------
def load(pat):
    R = []
    for fn in sorted(glob.glob(os.path.join(path(INP, "w0e2b", ""), pat))): R += list(csv.DictReader(open(fn)))
    return R
T = {"C2": [r for r in load("Results/Trace_C2_2052_part*.csv") if r["year"] == "2052"], "C1_2052": [r for r in load("Results/Trace_MAIN_2052_part*.csv") if r["year"] == "2052"], "C1_2053": [r for r in load("Results/Trace_MAIN_2052_part*.csv") if r["year"] == "2053"]}
RESK = ["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual", "household_cash_residual", "firm_cash_residual", "cash_delivery_wedge_residual"]
tb = []
for k, R in T.items():
    fin = [r for r in R if math.isfinite(num(r["cash_fiscal_delta"]))]
    vec = lambda r: max(abs(num(r[c])) for c in RESK if r.get(c) not in ("", None))
    best = min(fin, key=vec)
    seq = [r["branch"] for r in R]; sw = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    cap = seq.count("CAPACITY")
    tb.append([k, len(R), cap, len(R) - cap, sw, r6(vec(best)), best["iteration"], r6(vec(R[-1])), r6(num(R[-1]["cash_fiscal_delta"])), R[-1]["branch"]])
    chk(f"trace {k}: rows / capacity-branch rows / branch switches / best max-abs residual (iteration) / last", "INFO", f"{len(R)} / {cap} / {sw} / {vec(best):.4g} ({best['iteration']}) / {vec(R[-1]):.4g}", "", "all iterations are logged here (not sampled)")
wcsv("C2_Trace_Diagnosis.csv", ["trace", "rows", "capacity_branch_rows", "demand_branch_rows", "branch_switches", "best_max_abs_residual", "best_iteration", "last_max_abs_residual", "last_cash_fiscal_delta", "last_branch"], tb)
chk("C1 2052 converged at iteration", "INFO", T["C1_2052"][-1]["iteration"], "", "plain iteration, no bracket; C1 2053 stops after 1800; C2 2052 stops after 1800")
YC = {r["year"]: r for r in rows(INP, "w0e2b", "Results/Year_End_Residuals_C2.csv")}; YM = {r["year"]: r for r in rows(INP, "w0e2b", "Results/Year_End_Residuals_MAIN.csv")}
chk("committed iterations 2049-2051: C1 / C2", "INFO", "; ".join(f"{y}: {YM[str(y)]['iteration']} / {YC[str(y)]['iteration']}" for y in (2049, 2050, 2051)), "", "C2 uses plain iteration also in 2049 (bracket applies to 2049 only)")
mg = [[y, r6(f("C2", y, "real_gdp") / f("C2", y, "capacity")), r6(f("C2", y, "desired_real") / f("C2", y, "capacity") - 1), r6(f("MAIN", y, "real_gdp") / f("MAIN", y, "capacity")) if y in S["MAIN"] else ""] for y in range(2045, 2052)]
wcsv("C2_Capacity_Margin.csv", ["year", "C2_real_gdp_over_capacity", "C2_desired_over_capacity_minus_1", "C1_real_gdp_over_capacity"], mg)
chk("C2 latent-demand margin over capacity (desired_real/capacity-1): 2048 / 2049 / 2050 / 2051", "INFO", " / ".join(f"{x[2]:.4f}" for x in mg if x[0] in (2048, 2049, 2050, 2051)), "", "the margin shrinks to ~0.4% by 2051: C2 approaches the capacity/demand kink, as C1 did in 2049 and then crossed")
la = txt("w0e2b", "Code/Launch.sh"); ay = txt("w0e2b", "Code/AgentYear.patch")
chk("solve-year selection: C2 launcher sets SPE_TRADE_SOLVE_YEARS?", "INFO", f"launcher occurrences {cnt(la, 'SPE_TRADE_SOLVE_YEARS')}; patch default '2049' present {cnt(ay, 'SPE_TRADE_SOLVE_YEARS\",\"2049\"')}", "", "C2 therefore brackets only 2049 (static, from text); C1 needed 2053 added (LATE) and did not need 2052")
up = float(txt("w0e2b", "Code/Bracket_Upper.txt").strip())
for c in ("MAIN", "LATE"):
    for y in (2049, 2052, 2053, 2055):
        if (c, y) in C: pass
dom = {y: C[("LATE", y)][12] + 0 for y in (2049, 2052, 2053, 2055)}
chk("wedge bracket upper bound (2049 constant) vs identified domestic (to NFC) orders: 2049 / 2052 / 2053 / 2055", "INFO", f"{up:.1f} vs " + " / ".join(f"{sum(num(r['order']) for r in INV['LATE'] if r['year']==str(y) and r['payee']=='NFC'):.1f}" for y in (2049, 2052, 2053, 2055)), "", "upper bound is a search limit taken from 2049, not a proven bound for later years; compare with the wedge needed (undelivered to NFC) 2049: %.1f ..." % C[("LATE", 2049)][12])
wm = {y: f("LATE", y, "undelivered") for y in range(2049, 2056)}
chk("fixed legacy wedge (C1 LATE) above the largest fallback bracket endpoint 32 (WedgeSolve fallback candidates 8,16,32), years", "INFO", str([y for y, v in wm.items() if v > 32]), "", "static: roots above 32 cannot be bracketed by the fallback list and go to the joint least-squares branch; C2 2051 wedge is %.1f" % f("C2", 2051, "undelivered"))
chk("C1 vs C2 real GDP / capacity in the cash-delivery closure: 2050 / 2051", "INFO", f"{f('MAIN',2050,'real_gdp')/f('MAIN',2050,'capacity'):.3f} vs {f('C2',2050,'real_gdp')/f('C2',2050,'capacity'):.3f}; {f('MAIN',2051,'real_gdp')/f('MAIN',2051,'capacity'):.3f} vs {f('C2',2051,'real_gdp')/f('C2',2051,'capacity'):.3f}", "", "the bank-order sensitivity is NOT small in this closure (GDP differs by ~13%): the two cases sit on different branches; in the conventional closure the 2055 relative gap was 1.4e-5")
chk("formation_real C1 2048 -> 2049 -> 2050 vs C2", "INFO", f"{f('MAIN',2048,'formation_real'):.1f} -> {f('MAIN',2049,'formation_real'):.1f} -> {f('MAIN',2050,'formation_real'):.1f} vs C2 {f('C2',2048,'formation_real'):.1f} -> {f('C2',2049,'formation_real'):.1f} -> {f('C2',2050,'formation_real'):.1f}", "", "formation falls far more than the undelivered capex orders (a few trn), in C1 (demand branch) and also in C2 (capacity branch); the channel (cash constraint on investment funding, capex orders, other) is not decomposed in the fixed outputs and is not attributed")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], CH)
print(dict(collections.Counter(r[1] for r in CH)), len(CH))
