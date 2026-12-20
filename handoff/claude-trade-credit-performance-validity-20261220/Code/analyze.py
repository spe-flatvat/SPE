"""2049 non-convergence diagnosis (trace based, static) and finite trade-credit diagnostic on fixed outputs. No model re-run.
usage: analyze.py <inputs_dir> <out_dir>.  Declared tolerance for arithmetic identities: 1e-9 (never loosened)."""
import sys, os, csv, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import rows, num
from trade_credit import Terms, settle_order, collect_old_debt, roll_credit
INP, OUT = sys.argv[1], sys.argv[2]; TOL = 1e-9
def wcsv(name, head, data):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(data)
def r6(x): return "" if (x is None or x != x or x in (float("inf"), float("-inf"))) else round(x, 6)
CH = []
def chk(n, s, v, tol="", note=""): CH.append([n, s, v, tol, note])
RESK = ["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual", "household_cash_residual", "firm_cash_residual", "cash_delivery_wedge_residual"]
BLK = [(1, 400), (401, 750), (751, 1100), (1101, 1450), (1451, 1800)]   # restart schedule from AgentYear.patch (hh_trial_restart)
TR = {"Wedge": rows(INP, "wee37", "Results/CashWedge/Problem_Year_Trace.csv"), "Retry": rows(INP, "wee37", "Results/CashRetry/Problem_Year_Trace.csv")}
chk("trace rows / iteration step / last iteration", "INFO", "; ".join(f"{k}: {len(v)} rows, step {int(num(v[1]['iteration']))-int(num(v[0]['iteration']))}, last {v[-1]['iteration']}" for k, v in TR.items()), "", "the fixed trace samples every 25th iteration: statements about the 1800 iterations are sampled, not exhaustive")
chk("trace year", "PASS" if all(set(r["year"] for r in v) == {"2049"} for v in TR.values()) else "FAIL", "2049 only", "")
# ---- 1 branch and block diagnosis ----
dg = []; bs = []
for k, T in TR.items():
    vec = lambda r: max(abs(num(r[c])) for c in RESK if r.get(c) not in ("", None))
    for (a, b) in BLK:
        S = [r for r in T if a <= int(num(r["iteration"])) <= b]
        fin = [r for r in S if math.isfinite(num(r["cash_fiscal_delta"]))]
        cap = [r for r in S if abs(num(r["gdp_residual"])) == 0.0]; dem = [r for r in S if abs(num(r["gdp_residual"])) > 0.0]
        best = min(fin, key=vec) if fin else None
        dg.append([k, f"{a}-{b}", len(S), len(S) - len(fin), len(cap), len(dem), r6(vec(best)) if best else "", best["iteration"] if best else "", r6(vec(S[-1])), r6(num(S[-1]["cash_fiscal_delta"]))])
    allv = [vec(r) for r in T if math.isfinite(num(r["cash_fiscal_delta"]))]
    seq = [abs(num(r["gdp_residual"])) == 0.0 for r in T if math.isfinite(num(r["cash_fiscal_delta"]))]
    tr = sum(1 for i in range(1, len(seq)) if seq[i] != seq[i - 1])
    chk(f"{k}: best sampled max-abs residual over all finite rows (and its iteration)", "INFO", f"{min(allv):.4g} at {[r['iteration'] for r in T if math.isfinite(num(r['cash_fiscal_delta'])) and vec(r)==min(allv)][0]}", "", "no sampled row approaches 1e-9-class closure")
    chk(f"{k}: GDP branch switches (capacity-clipped residual==0 vs demand-side residual<0) between consecutive sampled rows", "INFO", f"{tr} of {len(seq)-1}; capacity-branch share {sum(seq)/len(seq):.2f}", "", "the iteration keeps crossing the kink target = min(capacity, latent demand/price)")
    ident = sum(1 for r in T if r["cash_delivery_wedge_residual"] not in ("",) and abs(num(r["expenditure_residual"]) + num(r["cash_delivery_wedge_residual"])) <= 1e-9)
    chk(f"{k}: rows where expenditure_residual == -wedge_residual (1e-9)", "INFO", f"{ident} of {len(T)}", "", "in the capacity branch the GDP-expenditure closure and the wedge closure are the same equation up to sign: two residual conditions cannot be driven to zero independently there")
    cb = [num(r["consumption_residual"]) for r in T if abs(num(r["gdp_residual"])) == 0.0 and math.isfinite(num(r["cash_fiscal_delta"]))]; db = [num(r["consumption_residual"]) for r in T if abs(num(r["gdp_residual"])) > 0.0 and math.isfinite(num(r["cash_fiscal_delta"]))]
    hb = [num(r["household_cash_residual"]) for r in T if abs(num(r["gdp_residual"])) == 0.0 and math.isfinite(num(r["cash_fiscal_delta"]))]
    bs.append([k, "capacity-clipped", len(cb), r6(sum(cb) / len(cb)) if cb else "", r6(sum(hb) / len(hb)) if hb else ""]); bs.append([k, "demand-side", len(db), r6(sum(db) / len(db)) if db else "", r6(sum(num(r["household_cash_residual"]) for r in T if abs(num(r["gdp_residual"])) > 0 and math.isfinite(num(r["cash_fiscal_delta"]))) / max(1, len(db)))])
    fz = [r["iteration"] for r in T if not math.isfinite(num(r["cash_fiscal_delta"]))]
    chk(f"{k}: restart rows (cash_fiscal_delta = inf) at iterations", "INFO", str(fz), "", "restart blocks reset the stepper; each block starts from the same residual vector (inf row)")
    CTL = ("price_identity_residual", "credit_controls_residual", "external_controls_residual", "government_market_residual", "insurance_market_residual", "boj_receipt_residual")
    last = [r for r in T if int(num(r["iteration"])) >= 1451 and math.isfinite(num(r["cash_fiscal_delta"]))]
    chk(f"{k}: max control residual by subsystem, iterations >=1451 (sampled)", "INFO", "; ".join(f"{c.split('_')[0]} {max(abs(num(r[c])) for r in last):.2g}" for c in CTL), "", "see Trace_Block_Diagnosis.csv; subsystem residuals are reported as found, not summarised as converged")
wcsv("Trace_Block_Diagnosis.csv", ["variant", "iteration_block", "sampled_rows", "restart_rows", "capacity_branch_rows", "demand_branch_rows", "best_max_abs_residual", "best_iteration", "last_max_abs_residual", "last_cash_fiscal_delta"], dg)
wcsv("Trace_Branch_Stats.csv", ["variant", "branch", "rows", "mean_consumption_residual", "mean_household_cash_residual"], bs)
a = TR["Wedge"]; b = TR["Retry"]
chk("Wedge vs Retry: final residuals (expenditure / cash-fiscal delta)", "INFO", f"{num(a[-1]['expenditure_residual']):.3f} / {num(a[-1]['cash_fiscal_delta']):.3f} vs {num(b[-1]['expenditure_residual']):.3f} / {num(b[-1]['cash_fiscal_delta']):.3f}", "", "different initial values and damping move the residual between the cash-fiscal and the expenditure components without removing it")
# ---- 2 annual state: wedge run vs fixed baseline ----
W = {int(r["year"]): r for r in rows(INP, "wee37", "Results/CashWedge/SQ_Diagnostic_Annual.csv")}
B1 = {int(r["year"]): r for r in rows(INP, "wee37", "Results/SQ_C1_Annual.csv")}
B2 = {int(r["year"]): r for r in rows(INP, "wee37", "Results/SQ_C2_Annual.csv")}
wy = sorted(W); chk("committed years in the cash-delivery diagnostic", "INFO", f"{wy[0]}-{wy[-1]} ({len(wy)} rows)", "", "2049 is not committed")
for nm, B in (("C1", B1), ("C2", B2)):
    chk(f"fixed conventional {nm}: 2049 committed with real GDP == capacity", "PASS" if abs(num(B[2049]["real_gdp"]) - num(B[2049]["capacity"])) < 1e-9 else "FAIL", f"{num(B[2049]['real_gdp']):.4f}", 1e-9, "the stop is specific to the cash-delivery closure, not to 2049 in the conventional closure")
m_ = num(W[2048]["import_leak_share"])
def rat(r): return num(r["RAT_unrealised_C_hh"]) + num(r["RAT_unrealised_I_hh"]) + num(r["RAT_unrealised_I_firm"])
tr_ = []
for y in wy:
    w = W[y]; b = B1[y]
    U = num(w["cash_delivery_unpaid_domestic_orders"]); Uc = num(w["cash_delivery_unpaid_capital_orders"]); E = num(w["cash_delivery_gdp_expenditure"])
    lat_w = (1 - m_) * rat(w); lat_b = (1 - m_) * rat(b)
    tr_.append([y, r6(U), r6(Uc), r6(E), r6(U / E), r6(lat_w), r6(lat_w / U if U else float("nan")), r6(num(w["capacity"]) - num(b["capacity"])), r6(num(w["real_gdp"]) - num(b["real_gdp"])), r6(num(w["cash_delivery_formation_real"]) - num(b["formation_real"])),
                r6(num(w["AP_NFC"])), r6(num(w["AP_NFC"]) / E * 365), r6(num(b["AP_NFC"])), r6(num(b["AP_NFC"]) / (num(b["gdp_expenditure_side"])) * 365)])
wcsv("Wedge_Trend.csv", ["year", "unpaid_domestic_orders", "of_which_capital_orders", "cash_expenditure_nominal", "unpaid_over_expenditure", "latent_excess_demand_nominal_(1-m)RAT", "latent_excess_over_unpaid", "capacity_minus_fixed_baseline", "real_gdp_minus_fixed_baseline", "formation_real_minus_fixed_baseline", "AP_NFC_diag", "AP_NFC_days_of_expenditure_diag", "AP_NFC_baseline", "AP_NFC_days_baseline"], tr_)
T_ = {r[0]: r for r in tr_}
chk("unpaid domestic orders 2027 -> 2048 (nominal); share of expenditure", "INFO", f"{T_[2027][1]:.3f} -> {T_[2048][1]:.3f}; {T_[2027][4]:.4f} -> {T_[2048][4]:.4f}", "", "the cash-only lower bound is a small share of expenditure but it grows")
chk("capacity feedback of the wedge: capacity minus fixed baseline 2030 / 2040 / 2048", "INFO", f"{T_[2030][7]:.3f} / {T_[2040][7]:.3f} / {T_[2048][7]:.3f}", "", "undelivered capital orders lower capital and next-year capacity; signed feedback through capital formation (positive early, negative by 2048)")
chk("latent excess demand vs unpaid orders (2048, wedge run; 2049 baseline static)", "INFO", f"{T_[2048][5]:.1f} vs {T_[2048][1]:.1f} (ratio {T_[2048][6]:.1f}); baseline 2049 latent excess {(1-m_)*rat(B1[2049]):.1f}", "", "static estimate: supply-binding with ~5x slack. The sampled trial rows nevertheless reach GDP residuals down to -6 (real), so the demand branch is entered through trial-variable excursions (household/firm cash-gap trial values), not through the 2049 state; not reproduced (native re-run not possible here)")
chk("AP_NFC expressed as days of cash expenditure 2048: diagnostic run vs fixed baseline", "INFO", f"{T_[2048][11]:.0f} vs {T_[2048][13]:.0f}", "", "payables stock vs flow of purchases; AP_NFC contains all NFC payables (not only trade invoices); compare with a 30-90 day order of magnitude for trade credit as an unobserved diagnostic range")
# ---- 3 mode comparison with finite trade credit (diagnostic values, never observed) ----
DAYS = (0, 1, 2, 5, 15, 30, 90)
mc = []; summ = []
for d in DAYS:
    open_c = 0.0; cumU = cumC = cumRep = cumUnd = 0.0; peak = 0.0
    for y in wy:
        if y == 2026: continue
        U = num(W[y]["cash_delivery_unpaid_domestic_orders"]); E = num(W[y]["cash_delivery_gdp_expenditure"])
        rec = collect_old_debt(open_c, E, 1.0)           # prior-year credit due within the year, repaid in cash first
        repaid = rec["recovered"]; open_c = roll_credit(open_c, 0.0, repaid)
        terms = Terms(status="DIAGNOSTIC", seller_consents=True, risk_ok=True, credit_limit=d / 365.0 * E, open_credit=open_c, sector_class="PRIVATE")
        r = settle_order(U, 0.0, U, terms)               # the otherwise-undelivered invoices, supply is already available (capacity-bound economy)
        open_c = roll_credit(open_c, r["credit"], 0.0)
        cumU += U; cumC += r["credit"]; cumRep += repaid; cumUnd += r["undelivered"]; peak = max(peak, open_c)
        mc.append([d, y, r6(U), r6(r["credit"]), r6(repaid), r6(r["credit"] - repaid), r6(r["undelivered"]), r6(open_c), r["reason"]])
    summ.append([d, r6(cumU), r6(cumC), r6(cumRep), r6(cumC - cumRep), r6(cumUnd), r6(open_c), r6(peak)])
wcsv("Trade_Credit_Mode_Comparison.csv", ["credit_days_diagnostic", "year", "unpaid_orders", "credit_delivery", "prior_credit_repaid_in_cash", "net_delivery_gain", "undelivered_after_credit", "credit_outstanding_close", "reason"], mc)
wcsv("Trade_Credit_Summary.csv", ["credit_days_diagnostic", "cum_unpaid_orders", "cum_credit_delivery", "cum_repaid", "cum_net_gain", "cum_undelivered", "credit_outstanding_2048", "peak_outstanding"], summ)
for s in summ:
    chk(f"finite credit {s[0]} days: cum credit / cum repaid / cum net gain / outstanding 2048 (of cum unpaid {s[1]:.1f})", "INFO", f"{s[2]:.1f} / {s[3]:.1f} / {s[4]:.1f} / {s[6]:.1f}", "", "diagnostic days, not observed; one-year terms: cumulative net delivery gain equals the outstanding stock (telescoping), so finite credit shifts timing and cannot offset a growing cumulative wedge")
    chk(f"finite credit {s[0]} days: arithmetic cum net gain == outstanding 2048", "PASS" if abs(s[4] - s[6]) < TOL else "FAIL", f"{abs(s[4]-s[6]):.3e}", TOL)
legacy_cum = sum(num(W[y]["cash_delivery_unpaid_domestic_orders"]) for y in wy if y > 2026)
chk("legacy conventional closure: unconditional payables created by these invoices (cumulative 2027-2048) vs AP_NFC fixed baseline 2048", "INFO", f"{legacy_cum:.1f} vs {num(B1[2048]['AP_NFC']):.1f}", "", "the conventional AP_NFC is not explained by the identified purchase invoices alone: most unpaid NFC payables arise from other items (not itemised in the fixed state)")
be = [r for r in tr_ if r[0] > 2026]
chk("break-even credit terms: unpaid orders / cash expenditure x 365 (days), min / max over 2027-2048", "INFO", f"{min(r[4] for r in be)*365:.2f} / {max(r[4] for r in be)*365:.2f} days", "", "a limit of a few days of purchases already covers the identified unpaid invoices in every year; the fixed conventional AP_NFC corresponds to 180-300 days")
chk("branch structure: capacity branch has one equation L(W)=W (expenditure residual == -wedge residual)", "INFO", "see rows identity count above", "", "AgentYear.patch: gross_order_ceiling = gdp + wedge, expenditure = ceiling-based total minus losses => expenditure residual = wedge - losses in the capacity branch")
# ---- 4 old-debt separation illustration on fixed baseline ----
ov = []
for y in (2040, 2045, 2048, 2050, 2055):
    ov.append([y, r6(num(B1[y]["AP_NFC"])), r6(num(B1[y]["AP_GOV"])), r6(num(B1[y]["AR_HH"])), r6(num(B1[y]["gdp_expenditure_side"]))])
wcsv("Old_Debt_Stock_Fixed.csv", ["year", "AP_NFC", "AP_GOV", "AR_HH", "gdp_expenditure_nominal"], ov)
chk("old debt: unpaid stocks are not new production (design rule); fixed baseline stocks 2048 AP_NFC / AP_GOV / AR_HH", "INFO", f"{num(B1[2048]['AP_NFC']):.1f} / {num(B1[2048]['AP_GOV']):.1f} / {num(B1[2048]['AR_HH']):.1f}", "", "collect_old_debt returns gdp/income contribution 0 by construction (tests V7)")
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], CH)
print(dict(collections.Counter(r[1] for r in CH)), len(CH))
