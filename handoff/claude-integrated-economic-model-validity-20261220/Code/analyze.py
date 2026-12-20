"""Independent cross-economy validity evaluation of the first-stage integrated model (fixed outputs only; no model re-run).
usage: analyze.py <inputs_dir> <out_dir>.  Declared tolerance for identities: 1e-6 trn (never loosened)."""
import sys, os, csv, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import rows, num
from vlib import *
INP, OUT = sys.argv[1], sys.argv[2]; TOL = 1e-6
YRS = list(range(2026, 2056))
def wcsv(name, head, data):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(data)
def r6(x): return "" if (x is None or x != x) else round(x, 6)
CH = []
def chk(name, status, value, tol="", note=""): CH.append([name, status, value, tol, note])

# ---------- load latest Work annual (73bc878f) ----------
A = rows(INP, "w73bc", "Results/Annual.csv")
D = {(r["case"], int(r["year"])): r for r in A}
CASES = sorted(set(r["case"] for r in A))
def g(c, y, k): return num(D[(c, y)][k])
def ser(c, k, ys=YRS): return [g(c, y, k) for y in ys]
Y2 = YRS[1:]
chk("input: case set and rows", "INFO", f"{CASES}; {len(A)} rows", "", "C1M1/C1M2/C1OFF/C2M1; target SQ C-0.5% peacetime 2026-2055")

# ---------- 1 supply / demand / price identities ----------
for c in CASES:
    m1 = max(abs(g(c, y, "real_gdp") - g(c, y, "capacity")) for y in YRS)
    m2 = max(abs(g(c, y, "gdp_nominal") - g(c, y, "real_gdp") * g(c, y, "nominal_deflator")) for y in YRS)
    m3 = max(abs(g(c, y, "HH_consumption") - g(c, y, "real_hh") * g(c, y, "nominal_deflator")) for y in YRS)
    m4 = max(abs(g(c, y, "I_firm") - g(c, y, "real_firm") * g(c, y, "nominal_deflator")) for y in Y2)
    chk(f"{c}: real GDP == capacity (all 30 years)", "PASS" if m1 < TOL else "FAIL", f"max {m1:.3e}", TOL, "identity holds; means GDP is wholly capacity-determined (demand never binds, no unmet demand is computed)")
    chk(f"{c}: nominal GDP == real GDP x deflator", "PASS" if m2 < TOL else "FAIL", f"max {m2:.3e}", TOL)
    chk(f"{c}: HH consumption == real_hh x deflator; I_firm == real_firm x deflator", "PASS" if max(m3, m4) < TOL else "FAIL", f"max {max(m3, m4):.3e}", TOL)
for c in CASES:
    ap = sum(g(c, y, "approved_total") for y in Y2 if g(c, y, "approved_total") == g(c, y, "approved_total")); dm = sum(g(c, y, "demand_hh") + g(c, y, "demand_nfc") for y in Y2 if g(c, y, "demand_nfc") == g(c, y, "demand_nfc")); ex = sum(g(c, y, "executed_total") for y in Y2 if g(c, y, "executed_total") == g(c, y, "executed_total"))
    cy = [y for y in Y2 if (g(c, y, "approved_total") == g(c, y, "approved_total")) and g(c, y, "approved_total") > 0]
    hh = sum(g(c, y, "demand_hh") for y in Y2 if g(c, y, "demand_hh") == g(c, y, "demand_hh"))
    chk(f"{c}: cumulative credit demand (NFC+HH) / approved / executed 2027-2055; years with approval; HH demand", "INFO", f"{dm:.3f} / {ap:.3f} / {ex:.3f}; {cy}; HH {hh:.3f}", "", "credit is NFC-only and confined to a few years (before the liquidity room turns negative in 2048); household credit demand is zero throughout")
    fl = first_year(Y2, [g(c, y, "signed_liquidity_at_screen") for y in Y2], lambda v: v < 0)
    chk(f"{c}: first year signed liquidity room < 0", "INFO", str(fl), "", "liquidity, not capital, binds (capital room positive throughout)")
    cm = min([v for y in Y2 for v in [g(c, y, "signed_capital_at_screen")] if v == v] or [float("nan")])
    chk(f"{c}: min signed capital room 2027-2055", "INFO", f"{cm:.3f}", "", "capital never binds")
# deflator / price
dfl = [g("C1M1", y, "nominal_deflator") for y in YRS]
chk("C1M1: deflator path 2026 -> 2027 -> 2055; implied annual inflation 2028-2055", "INFO", f"{dfl[0]:.4f} -> {dfl[1]:.4f} -> {dfl[-1]:.4f}; {cagr(dfl[1], dfl[-1], 28)*100:.2f}%/yr", "", "price path is an input of the baseline; not formed by demand-supply gap in fixed outputs")
rg = ser("C1M1", "real_gdp")
chk("C1M1: real GDP CAGR 2027-2055 / total change", "INFO", f"{cagr(rg[1], rg[-1], 28)*100:.3f}%/yr / {rel_diff(rg[1], rg[-1])*100:.1f}%", "", "capacity decline driven by baseline supply inputs; not decomposed in fixed outputs")

# ---------- 2 annual derived table (C1M1 and C2M1) ----------
SC = rows(INP, "w8d64", "Results/Sector_Cash_Annual.csv")
SD = {(r["case"], int(r["year"])): r for r in SC}
CL = rows(INP, "w8d64", "Results/Claims_By_Class.csv")
unp = collections.defaultdict(float); unp_cat = collections.defaultdict(float)
for r in CL:
    if r["case"] == "C1D2" and r["category"].endswith("_PAYABLE"): unp[int(r["year"])] += num(r["close"]); unp_cat[(int(r["year"]), r["category"])] += num(r["close"])
unp_priv = {int(r["year"]): num(r["close"]) for r in CL if False}
dr = []
for c in ("C1M1", "C2M1"):
    for y in YRS:
        gdp = g(c, y, "gdp_nominal"); kc = g(c, y, "capital_close")
        kp = g(c, y - 1, "capital_close") if y > 2026 else float("nan")
        inv = g(c, y, "real_firm") if y > 2026 else float("nan")
        dep = implied_dep(kp, inv, kc) if y > 2026 else float("nan")
        disp = g(c, y, "HH_disposable"); cons = g(c, y, "HH_consumption")
        ref = g(c, y, "existing_boj_paired_reserve_book"); res = g(c, y, "reserves_close")
        dr.append([c, y, r6(gdp), r6(g(c, y, "real_gdp")), r6(share(cons, gdp)), r6(share(g(c, y, "I_firm"), gdp)), r6(share(disp, gdp)),
                   r6(accrual_saving_rate(disp, cons) if disp == disp else float("nan")), r6(dep), r6(share(dep, kp) if kp == kp else float("nan")), r6(share(dep, gdp) if dep == dep else float("nan")),
                   r6(g(c, y, "gg_debt")), r6(share(g(c, y, "gg_debt"), gdp)), r6(g(c, y, "gg_pb")), r6(share(g(c, y, "gg_pb"), gdp)), r6(g(c, y, "AP_GOV")), r6(g(c, y, "government_unraised")),
                   r6(g(c, y, "AR_HH")), r6(share(g(c, y, "AR_HH"), disp) if disp == disp else float("nan")), r6(g(c, y, "DEP_HH")),
                   r6(res), r6(ref), r6(res - ref), r6(g(c, y, "signed_liquidity_at_screen")), r6(g(c, y, "signed_capital_at_screen")), r6(g(c, y, "equity_close")), r6(g(c, y, "dividends_payable_close")),
                   r6(g(c, y, "other_liability_unidentified")), r6(share(g(c, y, "other_liability_unidentified"), g(c, y, "assets_close")))])
wcsv("Annual_Derived.csv", ["case", "year", "gdp_nominal", "real_gdp", "cons_over_gdp", "I_firm_over_gdp", "disp_over_gdp", "accrual_saving_rate", "implied_depreciation_real", "implied_dep_rate_of_K", "implied_dep_over_nominal_gdp",
      "gg_debt", "gg_debt_over_gdp", "gg_pb", "gg_pb_over_gdp", "AP_GOV", "gov_unraised", "AR_HH", "AR_HH_over_disposable", "DEP_HH", "reserves_proxy", "boj_paired_reserve_book", "proxy_minus_boj_book", "signed_liquidity_room", "signed_capital_room",
      "FIN_equity", "dividends_payable", "other_liability_unidentified", "other_liab_share_of_assets"], dr)
d1 = {r[1]: r for r in dr if r[0] == "C1M1"}
H = ["case", "year", "gdp_nominal", "real_gdp", "cons_over_gdp", "I_firm_over_gdp", "disp_over_gdp", "accrual_saving_rate"]
chk("C1M1: accrual saving rate (disposable-consumption)/disposable 2027 -> 2041 -> 2055", "INFO", f"{d1[2027][7]:.3f} -> {d1[2041][7]:.3f} -> {d1[2055][7]:.3f}", "", "accrual (not cash) saving; observed SNA FY2024 household saving rate 0.8%")

# ---------- 3 bank balance sheet / rolls ----------
OL = rows(INP, "w73bc", "Results/Other_Liability_Decomposition.csv"); OD = {(r["case"], int(r["year"])): r for r in OL}
OLC = sorted(set(r["case"] for r in OL)); OLALL = OLC; OLC = [c for c in OLC if c in CASES]
chk("Other_Liability_Decomposition.csv case coverage", "INFO", str(OLALL), "", "cases in the file (only those also in Annual.csv are used here); only these cases are decomposed in the fixed file; other cases are not tested for this identity")
for c in OLC:
    m = max(abs(num(OD[(c, y)]["assets_close"]) - num(OD[(c, y)]["deposits_close"]) - num(OD[(c, y)]["equity_close"]) - num(OD[(c, y)]["dividends_payable_close"]) - num(OD[(c, y)]["other_liability_unidentified"])) for y in Y2)
    chk(f"{c}: FIN assets == deposits + equity + dividends payable + other liabilities", "INFO" if m < TOL else "FAIL", f"max {m:.3e}", TOL, "holds by construction because other liabilities is the balancing item (unidentified): not independent evidence of a closed balance sheet")
    mr = max(abs(g(c, y, "reserves_close") - g(c, y, "reserves_open_proxy") - g(c, y, "bank_cash_flow") + g(c, y, "reserve_leak_memo")) for y in Y2)
    mo = max(abs(g(c, y + 1, "reserves_open_proxy") - g(c, y, "reserves_close")) for y in YRS[1:-1])
    chk(f"{c}: reserves roll close = open + bank cash flow - reserve leak memo; open(t+1) = close(t)", "PASS" if max(mr, mo) < TOL else "FAIL", f"max {max(mr, mo):.3e}", TOL)
    md = max(abs(g(c, y, "deposits_close") - g(c, y, "deposits_open") - g(c, y, "legacy_deposit_net") - g(c, y, "deposits_created") + g(c, y, "deposits_destroyed")) for y in Y2)
    chk(f"{c}: deposits roll close = open + legacy net + created - destroyed", "PASS" if md < 1e-4 else "FAIL", f"max {md:.3e}", "1e-4", "tolerance for this row declared before first run: deposit net is reported at ~1e-5 precision")
    mv = max(abs(g(c, y, "dividends_payable_close") - (g(c, y - 1, "dividends_payable_close") if y > 2027 else 0) - g(c, y, "dividends_declared") + g(c, y, "dividends_paid")) for y in Y2)
    chk(f"{c}: dividends payable roll", "PASS" if mv < 1e-6 else "FAIL", f"max {mv:.3e}", TOL)
    gap = [g(c, y, "reserves_close") - g(c, y, "existing_boj_paired_reserve_book") for y in Y2]
    chk(f"{c}: reserve proxy minus BOJ paired book 2027 / 2048 / 2055", "INFO", f"{gap[0]:.1f} / {gap[2048-2027]:.1f} / {gap[-1]:.1f}", "", "BOJ counter book held at 394.859 while the bank reserve proxy falls: the two sides of reserves are not one balance (proxy != counterparty)")
    ol = [g(c, y, "other_liability_unidentified") for y in Y2]
    chk(f"{c}: other liabilities (unidentified) 2027 -> 2055; share of assets", "INFO", f"{ol[0]:.1f} -> {ol[-1]:.1f}; {d1[2027][28]:.3f} -> {d1[2055][28]:.3f}" if c == "C1M1" else f"{ol[0]:.1f} -> {ol[-1]:.1f}", "", "unidentified is not treated as zero risk")
fz = sum(v for c in CASES for y in Y2 for v in [g(c, y, "facility_draw")] if v == v)
chk("C1M1/C1M2/C2M1/C1OFF: BOJ facility draw summed over years (M2 gate; blank cells ignored)", "INFO", f"{fz:.6f}", "", "zero execution is a gate result (counterparties/collateral unconfirmed), not a verified positive use and not evidence of zero need")
chk("C1M1: dividends declared vs paid 2027-2055 cumulative; payable 2055", "INFO", f"{sum(g('C1M1', y, 'dividends_declared') for y in Y2):.1f} / {sum(g('C1M1', y, 'dividends_paid') for y in Y2):.1f}; {g('C1M1', 2055, 'dividends_payable_close'):.1f}", "", "owners' claims accumulate unpaid while equity rises (capital 2055 {:.1f})".format(g("C1M1", 2055, "equity_close")))

# ---------- 4 sector cash and unpaid ----------
S = sorted(k[8:] for k in SC[0] if k.startswith("cash_in_"))
for c in ("C1D2", "C2D2"):
    m = max(abs(sum(num(SD[(c, y)]["cash_in_" + s]) for s in S) - sum(num(SD[(c, y)]["cash_out_" + s]) for s in S)) for y in YRS)
    chk(f"{c}: sum over sectors cash in == cash out (annual)", "PASS" if m < 1e-6 else "FAIL", f"max {m:.3e}", TOL, "w8d64 D2 cash accounts (basis of M1 runs)")
mis = collections.defaultdict(float); mis55 = {}
for s in S:
    for y in Y2:
        d = num(SD[("C1D2", y)]["dep_" + s]) - num(SD[("C1D2", y - 1)]["dep_" + s]); n = num(SD[("C1D2", y)]["cash_in_" + s]) - num(SD[("C1D2", y)]["cash_out_" + s])
        mis[s] = max(mis[s], abs(d - n))
    mis55[s] = num(SD[("C1D2", 2055)]["cash_in_" + s]) - num(SD[("C1D2", 2055)]["cash_out_" + s])
chk("C1D2: sector net cash flow vs change in deposits (max abs gap by sector)", "INFO", "; ".join(f"{s} {mis[s]:.1f}" for s in S if mis[s] > 1e-6), "", "net cash != change in deposit for HH, NFC, GOV, ROW, CLR (financing legs, unpaid settlement and non-deposit cash uses are not itemised in the fixed outputs): not reconcilable from fixed data")
chk("C1D2 2055: net cash ROW / NFC / CLR / HH / GOV", "INFO", " / ".join(f"{mis55[s]:.1f}" for s in ("ROW", "NFC", "CLR", "HH", "GOV")), "", "ROW receives net cash yet ROW deposits stay 0")
gdpn = lambda y: g("C1M1", y, "gdp_nominal")
UP = [[y, r6(unp[y]), r6(gdpn(y)), r6(unp[y] / gdpn(y))] + [r6(unp_cat[(y, k)]) for k in ("GOV_PAYABLE", "SS_PAYABLE", "NFC_PAYABLE", "ROW_PAYABLE", "FIN_PAYABLE")] for y in YRS]
wcsv("Unpaid_Stock.csv", ["year", "payables_total_C1D2", "gdp_nominal_C1M1", "ratio_to_gdp", "GOV_PAYABLE", "SS_PAYABLE", "NFC_PAYABLE", "ROW_PAYABLE", "FIN_PAYABLE"], UP)
chk("unpaid payables stock (C1D2) 2027 / 2041 / 2048 / 2055", "INFO", f"{unp[2027]:.1f} / {unp[2041]:.1f} / {unp[2048]:.1f} / {unp[2055]:.1f}", "", f"ratio to nominal GDP {unp[2027]/gdpn(2027):.2f} / {unp[2041]/gdpn(2041):.2f} / {unp[2048]/gdpn(2048):.2f} / {unp[2055]/gdpn(2055):.2f}")
cashinH = [num(SD[("C1D2", y)]["cash_in_HH"]) for y in YRS]
chk("household: AR_HH (receivable) 2055 vs HH disposable 2055 and HH cash inflow 2055", "INFO", f"{g('C1M1', 2055, 'AR_HH'):.0f} vs {g('C1M1', 2055, 'HH_disposable'):.0f} and {cashinH[-1]:.0f}", "", "household unpaid receivable is a multiple of annual income; cash saving vs accrual saving diverge")

# ---------- 5 government financing ----------
gv = []
for y in Y2[1:]:
    deficit = -g("C1M1", y, "gg_pb"); dd = g("C1M1", y, "gg_debt") - g("C1M1", y - 1, "gg_debt"); dap = g("C1M1", y, "AP_GOV") - g("C1M1", y - 1, "AP_GOV")
    gv.append([y, r6(deficit), r6(dd), r6(dap), r6(deficit - dd - dap), r6(g("C1M1", y, "government_issue")), r6(g("C1M1", y, "government_unraised"))])
wcsv("Government_Financing.csv", ["year", "primary_deficit(-gg_pb)", "delta_gg_debt", "delta_AP_GOV_unpaid", "residual", "issue_placed", "unraised"], gv)
G = {r[0]: r for r in gv}
chk("government: share of primary deficit absorbed by rising unpaid (dAP_GOV) 2049-2055 cumulative", "INFO", f"{sum(G[y][3] for y in range(2049, 2056))/sum(G[y][1] for y in range(2049, 2056)):.2f}", "", "from 2044 the deficit is increasingly settled by non-payment; gg_debt flat 2048-2055 ({:.0f} -> {:.0f}) while pb deficit {:.0f}-{:.0f}/yr".format(g("C1M1", 2048, "gg_debt"), g("C1M1", 2055, "gg_debt"), -g("C1M1", 2048, "gg_pb"), -g("C1M1", 2055, "gg_pb")))
chk("government: primary deficit / GDP 2027 -> 2055; first year AP_GOV > 0.5", "INFO", f"{-g('C1M1',2027,'gg_pb')/gdpn(2027):.3f} -> {-g('C1M1',2055,'gg_pb')/gdpn(2055):.3f}; {first_year(Y2, [g('C1M1',y,'AP_GOV') for y in Y2], lambda v: v > 0.5)}", "", "gg_pb is the fixed output's primary balance; interest not itemised")

# ---------- 6 anchor 2026 -> 2027 and key years ----------
KY = (2026, 2027, 2028, 2041, 2042, 2048, 2049, 2055)
KV = ["gdp_nominal", "real_gdp", "HH_consumption", "real_hh", "I_firm", "HH_disposable", "capital_close", "DEP_HH", "DEP_NFC", "AR_HH", "AP_GOV", "gg_debt", "gg_pb", "reserves_close", "signed_liquidity_at_screen", "equity_close", "other_liability_unidentified", "bonds_close", "loans_hh_close"]
wcsv("Key_Years.csv", ["case", "year"] + KV, [[c, y] + [r6(g(c, y, k)) for k in KV] for c in ("C1M1", "C2M1") for y in KY])
c26, c27 = g("C1M1", 2026, "HH_consumption"), g("C1M1", 2027, "HH_consumption")
chk("anchor->2027: nominal HH consumption change 2026->2027", "INFO", f"{c26:.2f} -> {c27:.2f} ({rel_diff(c26, c27)*100:.1f}%); real_hh {rel_diff(g('C1M1',2026,'real_hh'), g('C1M1',2027,'real_hh'))*100:.1f}%; real GDP {rel_diff(g('C1M1',2026,'real_gdp'), g('C1M1',2027,'real_gdp'))*100:.2f}%", "", "consumption steps down while GDP barely moves: the anchor consumption and the 2027 household rule are not on one definition")
OLD = rows(INP, "w2812", "Annual.csv")
OS = {int(r["year"]): r for r in OLD if (r["condition"], r["path"], r["risk_case"], r["policy"]) == ("C", "NEGATIVE_M05", "BACKGROUND", "SQ")}
chk("old model (B12-12 C/NEGATIVE_M05/BACKGROUND/SQ) 2026 consumption_real vs new anchor consumption", "INFO", f"{num(OS[2026]['consumption_real_trn']):.3f} (real) vs {c26:.3f} (treated as nominal; real_hh {g('C1M1',2026,'real_hh'):.3f})", "", "same number 348 is a real value in the old model and a nominal value in the new: unit/definition inconsistency of ~3.4% at the anchor (M20 nominal-anchor HOLD unchanged)")
oc = []
for y in (2026, 2027, 2028, 2041, 2042, 2048, 2055):
    o = OS[y]; n = "C1M1"
    oc.append([y, r6(num(o["real_gdp_trn"])), r6(g(n, y, "real_gdp")), r6(num(o["nominal_gdp_trn"])), r6(g(n, y, "gdp_nominal")), r6(num(o["consumption_real_trn"])), r6(g(n, y, "real_hh")),
               r6(num(o["capital_close"])), r6(g(n, y, "capital_close")), r6(num(o["formation"])), r6(g(n, y, "real_firm")), r6(num(o["depreciation"])), r6(num(d1[y][8])), r6(num(o["price_index"])), r6(g(n, y, "nominal_deflator")), r6(num(o["gg_pb"])), r6(g(n, y, "gg_pb")), r6(num(o["unmet_demand_real_trn"]))])
wcsv("Old_New_Comparison.csv", ["year", "old_real_gdp", "new_real_gdp", "old_nominal_gdp", "new_nominal_gdp", "old_consumption_real", "new_real_hh", "old_capital", "new_capital", "old_formation", "new_real_firm", "old_depreciation", "new_implied_dep", "old_price_index", "new_deflator", "old_gg_pb", "new_gg_pb", "old_unmet_demand"], oc)
chk("old vs new real GDP 2027 / 2028 / 2055", "INFO", f"{num(OS[2027]['real_gdp_trn']):.3f} vs {g('C1M1',2027,'real_gdp'):.3f}; {num(OS[2028]['real_gdp_trn']):.3f} vs {g('C1M1',2028,'real_gdp'):.3f}; {num(OS[2055]['real_gdp_trn']):.3f} vs {g('C1M1',2055,'real_gdp'):.3f}", "", "2027 identical (shared baseline); paths separate from 2028: supply input of the new run differs, cause not identifiable from fixed outputs")
chk("old vs new capital 2055; real consumption 2055; unmet demand (old) 2055", "INFO", f"{num(OS[2055]['capital_close']):.0f} vs {g('C1M1',2055,'capital_close'):.0f}; {num(OS[2055]['consumption_real_trn']):.0f} vs {g('C1M1',2055,'real_hh'):.0f}; {num(OS[2055]['unmet_demand_real_trn']):.0f}", "", "old: supply-binding with unmet demand; new: no unmet-demand concept, consumption real 36% lower; capital old falls 10%, new falls 0.6% from 2027")

# ---------- 7 C1 / C2 closeness ----------
cd = []; DV = ["real_gdp", "HH_consumption", "I_firm", "gg_debt", "AP_GOV", "AR_HH", "DEP_HH", "bonds_close", "reserves_close", "equity_close", "loans_hh_close", "government_unraised", "signed_liquidity_at_screen", "capital_close", "HH_disposable"]
fd = {}
for k in DV:
    a, b = ser("C1M1", k), ser("C2M1", k)
    fd[k] = first_divergence(YRS, a, b, 1e-6)
    d = [y_ - x_ if (x_ == x_ and y_ == y_) else 0.0 for x_, y_ in zip(a, b)]
    cd.append([k, fd[k], r6(d[-1]), r6(share(d[-1], b[-1]) if b[-1] == b[-1] else float('nan')), r6(max(abs(x) for x in d)), r6(cum(d)[-1])])
wcsv("C1_C2_Difference.csv", ["variable", "first_year_abs_diff>1e-6", "C2-C1_2055", "relative_2055", "max_abs_diff", "cumulative_diff_2026_2055"], cd)
chk("C1/C2 first divergence year by variable (tol 1e-6)", "INFO", "; ".join(f"{k}:{fd[k]}" for k in DV), "", "identical through 2041 for real variables; bank-order choice enters only after fixed order and expected-return order diverge")
rel = abs(g("C2M1", 2055, "real_gdp") - g("C1M1", 2055, "real_gdp")) / g("C1M1", 2055, "real_gdp")
chk("C1/C2 2055 relative difference: real GDP / HH consumption / government unpaid / AR_HH", "INFO", f"{rel:.2e} / {abs(g('C2M1',2055,'HH_consumption')/g('C1M1',2055,'HH_consumption')-1):.2e} / {abs(g('C2M1',2055,'AP_GOV')/g('C1M1',2055,'AP_GOV')-1):.3f} / {abs(g('C2M1',2055,'AR_HH')/g('C1M1',2055,'AR_HH')-1):.3f}", "", "GDP closeness is mechanical (capacity common, credit zero); the unpaid/receivable stocks differ by 1.5-2.4%, i.e. the mechanism acts on settlement stocks, not on output")
chk("C1/C2 cumulative difference in HH consumption 2026-2055 as share of cumulative GDP", "INFO", f"{cum([b-a for a,b in zip(ser('C1M1','HH_consumption'),ser('C2M1','HH_consumption'))])[-1]/sum(ser('C1M1','gdp_nominal')):.5f}", "", "single-year gaps are <0.3% of consumption; cumulative stays 0.0x% of GDP")

# ---------- 8 statistics comparison ----------
SNA = rows(INP, "w6d68", "Data/Extracted/2024a1_jp.csv"); SH = rows(INP, "w6d68", "Data/Extracted/2024i5_jp.csv"); FOF = rows(INP, "w6d68", "Data/Extracted/sjlong.csv")
def sna(key, kind="a1"):
    src = SNA if kind == "a1" else SH
    for r in src:
        if r["period"] == "2024" and r["period_basis"] == "FY" and r["price_basis"] == "nominal" and r["unit"] == "JPY_BILLION" and r["item"].split()[0] == key and r["sector"] in ("一国経済", "家計（個人企業を含む）"): return num(r["value"]) / 1e3
    raise KeyError(key)
def gdp_sna():
    for r in SNA:
        if r["period"] == "2024" and r["period_basis"] == "FY" and r["price_basis"] == "nominal" and r["item"].strip() == "国内総生産" and r["sector"] == "一国経済": return num(r["value"]) / 1e3
GDP = gdp_sna(); C = sna("1.7"); GFCF = sna("1.9"); CFC = sna("1.3"); GC = sna("1.8"); EX = sna("1.11"); IM = sna("1.12")
DISP = sna("2.4", "i5"); HC = sna("4.1", "i5"); HS = sna("4.2", "i5")
def fof(code, item, sect):
    for r in FOF:
        if r["period"] == "2025CY" and r["period_basis"] == "CY_END" and r["sector"].startswith(sect + " ") and "残高" in r["sector"] and r["item"].startswith(item): return num(r["value"]) / 1e4
    raise KeyError(item)
hh_dep = fof(0, "A/A", "9"); dt_loans = fof(0, "C/A", "12"); dt_dep = fof(0, "A/L", "12"); dt_res = fof(0, "A/A", "12"); gov_d = fof(0, "D/L", "8"); gov_c = fof(0, "C/L", "8")
m = lambda k, y=2027, c="C1M1": g(c, y, k)
M = [["GDP nominal FY2024 (observed) vs model 2026 anchor", r6(GDP), r6(m("gdp_nominal", 2026)), "scope/year differ (M20 anchor nominal 600 HOLD)", "ALIGNED_ORDER_OF_MAGNITUDE"],
     ["private final consumption / GDP (SNA national 1.7)", r6(C / GDP), r6(m("HH_consumption", 2026) / m("gdp_nominal", 2026)), "model 2026 anchor", "PROXY"],
     ["", "", r6(m("HH_consumption") / m("gdp_nominal")), "model 2027", "PROXY (step down vs anchor)"],
     ["", "", r6(m("HH_consumption", 2055) / m("gdp_nominal", 2055)), "model 2055", "no observed counterpart"],
     ["household sector consumption / disposable income (SNA household 4.1/2.4)", r6(HC / DISP), r6(m("HH_consumption") / m("HH_disposable")), "model 2027 HH_consumption/HH_disposable", "PROXY (model HH_consumption scope unconfirmed)"],
     ["household saving rate (net saving / disposable)", r6(HS / DISP), r6(accrual_saving_rate(m("HH_disposable"), m("HH_consumption"))), "model 2027 accrual", "ALIGNED (definition: accrual)"],
     ["", "", r6(accrual_saving_rate(m("HH_disposable", 2055), m("HH_consumption", 2055))), "model 2055 accrual", "model assumption path"],
     ["household disposable income / GDP", r6(DISP / GDP), r6(m("HH_disposable") / m("gdp_nominal")), "model 2027", "PROXY"],
     ["GFCF / GDP (all sectors, SNA 1.9)", r6(GFCF / GDP), r6(m("I_firm") / m("gdp_nominal")), "model I_firm only (firm), 2027", "NOT ALIGNED (firm-only vs all sectors)"],
     ["consumption of fixed capital / GDP (SNA 1.3)", r6(CFC / GDP), r6(d1[2027][10]), "model implied depreciation / nominal GDP 2027 (derived)", "PROXY (derived, capital scope differs)"],
     ["GFCF / CFC (SNA)", r6(GFCF / CFC), r6(m("I_firm") / (d1[2027][8] * m("nominal_deflator"))), "model I_firm / implied depreciation, 2027 (nominal)", "PROXY"],
     ["government final consumption + net exports + inventory / GDP", r6((GC + EX - IM) / GDP), r6(1 - (m("HH_consumption") + m("I_firm")) / m("gdp_nominal")), "model residual GDP-C-I_firm 2027 (includes non-firm investment)", "NOT ALIGNED (residual)"],
     ["household cash & deposits (FoF 2025CY) vs model DEP_HH 2026", r6(hh_dep), r6(m("DEP_HH", 2026)), "model/observed ratio %.3f" % (m("DEP_HH", 2026) / hh_dep), "PROXY (single-year stock)"],
     ["deposit takers loans (FoF 2025CY) vs model bank loans 2026 (HH+NFC+other)", r6(dt_loans), r6(m("loans_open_hh") + m("loans_open_nfc") + m("other_loans")), "model = 2027 opening balances (= 2026 close); ratio %.3f" % ((m("loans_open_hh") + m("loans_open_nfc") + m("other_loans")) / dt_loans), "PROXY"],
     ["deposit takers deposits (FoF) vs model FIN deposits 2026", r6(dt_dep), r6(m("deposits_open")), "model = 2027 opening deposits (= 2026 close); ratio %.3f" % (m("deposits_open") / dt_dep), "PROXY (scope: deposit takers vs model FIN)"],
     ["deposit takers cash & deposits assets (FoF) vs model reserve proxy 2026", r6(dt_res), r6(m("reserves_open_proxy")), "model = 2027 opening proxy; not a reserve balance", "NOT ALIGNED (definition)"],
     ["general government debt securities + loans liabilities (FoF 2025CY) vs model gg_debt 2027", r6(gov_d + gov_c), r6(m("gg_debt")), "scope unconfirmed (gross, includes FILP bonds)", "PROXY"],
     ["BOJ lending (FoF 2025CY) vs model facility draw", r6(fof(0, "C/A", "11")), "0", "gate result, not verified use", "UNIDENTIFIED (observed >0, model 0)"],
     ["government unpaid/delinquent stock", "no observed counterpart", r6(m("AP_GOV", 2055)), "model 2055", "MODEL ASSUMPTION / unidentified"],
     ["payables stock (C1D2) / GDP 2055", "no observed counterpart", r6(unp[2055] / gdpn(2055)), "", "MODEL ASSUMPTION / unidentified"]]
wcsv("Statistics_Comparison.csv", ["item", "observed", "model", "note", "alignment"], M)
chk("statistics: household saving 0.8% observed vs accrual 2.3% (2027) -> 29% (2055)", "INFO", f"{HS/DISP:.4f} vs {d1[2027][7]:.4f} -> {d1[2055][7]:.4f}", "", "single-year observation, not a calibration target")
chk("statistics: observed GFCF/GDP, CFC/GDP vs model firm investment/GDP, implied dep/GDP (2027)", "INFO", f"{GFCF/GDP:.3f}, {CFC/GDP:.3f} vs {m('I_firm')/m('gdp_nominal'):.3f}, {d1[2027][10]:.3f}", "", "capital scope differs; not forced")
chk("statistics: model HH disposable / GDP 2027 vs observed", "INFO", f"{m('HH_disposable')/m('gdp_nominal'):.3f} vs {DISP/GDP:.3f}", "", "within 2.5pp: closest aligned ratio")

# ---------- 9 w73bc self-checks reused ----------
WC = rows(INP, "w73bc", "Results/Checks.csv")
cnt = collections.Counter(r["status"] for r in WC)
chk("reused: Work 73bc878f Checks.csv status counts (not independent)", "INFO", str(dict(cnt)), "", "reused as given; counted separately from this evaluation")


# ---------- 10 event timeline (C1M1) ----------
def nz(v): return v if v == v else 0.0
ev = []
for y in YRS:
    ev.append([y, r6(g("C1M1", y, "DEP_NFC")), r6(nz(g("C1M1", y, "demand_nfc"))), r6(nz(g("C1M1", y, "executed_total"))), r6(g("C1M1", y, "AR_HH")), r6(g("C1M1", y, "AP_GOV")), r6(nz(g("C1M1", y, "government_unraised"))),
               r6(g("C1M1", y, "signed_liquidity_at_screen")), r6(nz(g("C1M1", y, "dividends_payable_close"))), r6(unp[y]), r6(g("C1M1", y, "DEP_HH"))])
wcsv("Event_Timeline.csv", ["year", "DEP_NFC", "credit_demand_NFC", "credit_executed", "AR_HH", "AP_GOV", "government_unraised", "signed_liquidity_room", "dividends_payable", "payables_total_C1D2", "DEP_HH"], ev)
nf = first_year(YRS, ser("C1M1", "DEP_NFC"), lambda v: v < 1.0)
chk("C1M1: first year NFC deposits < 1 trn; last year of NFC credit demand", "INFO", f"{nf}; {max(y for y in Y2 if nz(g('C1M1', y, 'demand_nfc')) > 0)}", "", "firm liquidity is exhausted after the credit window; afterwards firms are cash-short and settle by non-payment (unpaid NFC payables {:.0f} in 2055)".format(unp_cat[(2055, "NFC_PAYABLE")]))
dAR = [g("C1M1", y, "AR_HH") - g("C1M1", y - 1, "AR_HH") for y in Y2]
chk("C1M1: AR_HH annual increase 2040 vs 2041", "INFO", f"{g('C1M1',2040,'AR_HH')-g('C1M1',2039,'AR_HH'):.1f} vs {g('C1M1',2041,'AR_HH')-g('C1M1',2040,'AR_HH'):.1f}", "", "break at 2041 coincides with the end of NFC credit and NFC deposit exhaustion; common to C1 and C2 (their divergence starts 2042)")

chk("NFC: credit demand 2041-2055 vs NFC payables 2040 -> 2055", "INFO", f"{sum(nz(g('C1M1', y, 'demand_nfc')) for y in range(2041, 2056)):.3f} vs {unp_cat[(2040, 'NFC_PAYABLE')]:.1f} -> {unp_cat[(2055, 'NFC_PAYABLE')]:.1f}", "", "after NFC deposits are exhausted firms generate no credit demand and the funding gap is carried as unpaid payables: unpaid, not bank credit, is the marginal funding source")
k27, k55, cap27, cap55 = g("C1M1", 2027, "capital_close"), g("C1M1", 2055, "capital_close"), g("C1M1", 2027, "capacity"), g("C1M1", 2055, "capacity")
chk("capital vs capacity 2027 -> 2055", "INFO", f"capital {rel_diff(k27, k55)*100:+.1f}%, capacity {rel_diff(cap27, cap55)*100:+.1f}%", "", "capacity falls while capital rises: capacity is not driven by the reproduced capital in the fixed outputs, so investment/capital-renewal policy does not reach GDP in this stage")
# ---------- 11 defects and readiness ----------
cumgdp = sum(ser("C1M1", "gdp_nominal", Y2)); exec_c = sum(nz(g("C1M1", y, "executed_total")) for y in Y2)
ex_flag = lambda v: v
DEF = [
 ["S1", "High", "MANDATORY_BEFORE_COMPARISON", "GDP is wholly supply/capacity-determined; demand, credit, capital renewal and household behaviour do not reach GDP",
  f"real_gdp==capacity max diff 0 (4 cases); executed bank credit {exec_c:.1f} trn over 2027-2055 = {exec_c/cumgdp*100:.2f}% of cumulative GDP, NFC-only, years 2034-2040; household credit 0; capital {rel_diff(k27,k55)*100:+.1f}% vs capacity {rel_diff(cap27,cap55)*100:+.1f}%",
  "policy effects via demand, credit or investment cannot move GDP; only baseline capacity inputs and fiscal/settlement flows can differ across SQ/F/N3",
  "declare GDP as an input-determined series in the comparison; compare cash-settled fiscal, income and settlement outcomes; later add demand-gap/utilisation and capital->capacity links (not a target)"],
 ["S2", "High", "MANDATORY_BEFORE_COMPARISON", "Unpaid payables are the marginal funding source and exceed GDP many times; net cash flow does not reconcile with deposits for five sectors",
  f"payables (C1D2) {unp[2027]:.0f} -> {unp[2055]:.0f} trn = {unp[2055]/gdpn(2055):.1f}x nominal GDP; NFC credit demand 2041-2055 = 0 while NFC payables {unp_cat[(2040,'NFC_PAYABLE')]:.0f} -> {unp_cat[(2055,'NFC_PAYABLE')]:.0f}; max |dDeposit - net cash| " + ", ".join(f"{s} {mis[s]:.0f}" for s in ("ROW", "NFC", "CLR", "GOV", "HH")),
  "accrual and cash outcomes of any policy diverge; tax, benefit and profit results measured on accrual overstate cash received; sector deposits cannot be audited from the fixed outputs",
  "publish per-sector cash identity (dDeposit = net cash + financing legs + settlement of unpaid); report unpaid by payer/payee as a separate outcome; use cash-settled flows for comparison; gate by diagnostic ratio (never as a target)"],
 ["S3", "High", "MANDATORY_BEFORE_COMPARISON", "Government deficit is increasingly carried as non-payment and unplaced issuance rather than bonds",
  f"AP_GOV first >0.5 in 2044, {g('C1M1',2055,'AP_GOV'):.0f} trn in 2055; dAP_GOV / primary deficit 2049-2055 = {sum(G[y][3] for y in range(2049,2056))/sum(G[y][1] for y in range(2049,2056)):.2f}; gg_debt {g('C1M1',2048,'gg_debt'):.0f} -> {g('C1M1',2055,'gg_debt'):.0f}; unraised 2055 {g('C1M1',2055,'government_unraised'):.1f}",
  "fiscal policies (F, N3) would be compared on how much payment is deferred rather than on financed outlays; debt/GDP appears stable only because payment is withheld",
  "separate the comparison's fiscal outcome into bond-financed, unplaced and deferred parts; Owner decision needed whether government payment deferral is an acceptable model state (no automatic BOJ underwriting)"],
 ["S4", "High", "MANDATORY_BEFORE_COMPARISON", "2026 anchor to 2027 consumption break and nominal/real definition mismatch with the old model",
  f"HH consumption {c26:.1f} -> {c27:.1f} ({rel_diff(c26,c27)*100:.1f}%) while real GDP {rel_diff(g('C1M1',2026,'real_gdp'),g('C1M1',2027,'real_gdp'))*100:.2f}%; old model 2026 consumption_real 348.0 equals new nominal 347.985",
  "levels of consumption-linked taxes and saving in all policies start from a common but undefined jump; ratios to the old model are not comparable in 2026-27",
  "align the anchor definition (nominal vs real, scope of HH_consumption) and show the 2026->2027 bridge before comparison; M20 nominal-anchor HOLD stays"],
 ["S5", "High", "MANDATORY_REPORTING", "Reserve proxy is not the BOJ counter balance; FIN liquidity exhausted from 2048; facility use unconfirmed (zero)",
  f"proxy minus BOJ paired book: {g('C1M1',2027,'reserves_close')-394.859:.1f} (2027), {g('C1M1',2048,'reserves_close')-394.859:.1f} (2048), {g('C1M1',2055,'reserves_close')-394.859:.1f} (2055); signed liquidity room first <0 in 2048; capital room min {min(nz(g('C1M1',y,'signed_capital_at_screen')) for y in Y2):.0f}; facility draw 0",
  "bank behaviour after 2048 (no new credit, unpaid dividends, unplaced issuance) is driven by an unreconciled proxy; credit window had ended in 2040 so GDP is unaffected, but bond placement and bank equity are",
  "report the proxy/counter-book gap in every comparison; do not assume positive facility use; define one reserve balance consistent with the BOJ side"],
 ["L1", "Medium", "LATER", "FIN other liabilities is an unidentified balancing item; dividends accumulate unpaid while equity rises",
  f"other liabilities {g('C1M1',2027,'other_liability_unidentified'):.0f} -> {g('C1M1',2055,'other_liability_unidentified'):.0f} ({d1[2027][28]:.3f} -> {d1[2055][28]:.3f} of assets); dividends payable {g('C1M1',2055,'dividends_payable_close'):.0f}; equity {g('C1M1',2055,'equity_close'):.0f}",
  "bank-side results are not independent of the plug; unidentified is not zero risk", "decompose by instrument against FoF liabilities of deposit takers (observed non-deposit liabilities share is available)"],
 ["L2", "Medium", "LATER", "Household accrual saving rises far above the observed rate; household receivables accumulate",
  f"accrual saving {d1[2027][7]:.3f} -> {d1[2055][7]:.3f} vs observed 0.008 (FY2024); AR_HH 2055 {g('C1M1',2055,'AR_HH'):.0f} = {g('C1M1',2055,'AR_HH')/g('C1M1',2055,'HH_disposable'):.1f}x disposable income",
  "household demand lags income; consumption share of GDP falls 0.483 -> 0.383", "reconcile accrual vs cash saving; stock-flow check of household assets (single-year observation not a calibration target)"],
 ["L3", "Medium", "LATER", "Capital reproduction: depreciation, formation and capital scope",
  f"implied dep rate {d1[2027][9]:.3f} -> {d1[2055][9]:.3f} of K; firm investment/GDP {d1[2027][5]:.3f} -> {d1[2055][5]:.3f} vs observed GFCF/GDP {GFCF/GDP:.3f} (all sectors); capital {rel_diff(k27,k55)*100:+.1f}%",
  "capital-renewal policies cannot be assessed until investment scope and depreciation are tied to the capacity link", "state capital scope; tie formation/depreciation to statistics scope; add capital->capacity link"],
 ["L4", "Medium", "LATER", "External settlement: ROW receives net cash but holds no deposits; BOP funding zero",
  f"ROW net cash 2055 {mis55['ROW']:.1f}; dep_ROW 0; max |dDeposit - net| ROW {mis['ROW']:.0f}", "external settlement of policy-induced import/export changes cannot be traced", "itemise ROW settlement (financing leg) without reserve-asset or automatic BOP funding"],
 ["L5", "Medium", "LATER", "C1/C2 closeness is mechanical, not an economic result",
  f"identical through 2041; first divergence 2042; 2055 relative gap real GDP {rel:.1e}, HH consumption {abs(g('C2M1',2055,'HH_consumption')/g('C1M1',2055,'HH_consumption')-1):.1e}, AP_GOV {abs(g('C2M1',2055,'AP_GOV')/g('C1M1',2055,'AP_GOV')-1):.3f}",
  "C1/C2 is not an informative axis for policy comparison; it changes settlement stocks only", "use one bank order as common condition; keep the other as a sensitivity row"],
 ["L6", "Medium", "LATER", "Old vs new structure: capacity paths separate from 2028; unmet-demand concept removed",
  f"real GDP 2028 old {num(OS[2028]['real_gdp_trn']):.1f} vs new {g('C1M1',2028,'real_gdp'):.1f}; 2055 {num(OS[2055]['real_gdp_trn']):.0f} vs {g('C1M1',2055,'real_gdp'):.0f}; old unmet demand 2055 {num(OS[2055]['unmet_demand_real_trn']):.0f}", "SQ/F/N3 results will not be commensurable with B12-12 numbers", "state the capacity input used in the new run; compare only inside one framework"]]
wcsv("Defects.csv", ["id", "severity", "timing", "defect", "evidence", "impact_path", "minimal_improvement"], DEF)
RD = [["(a) limited policy comparison can proceed", "NOT SUPPORTED as unconditional", "S1-S4 are open; a comparison now would mostly measure input-determined GDP and unpaid/deferral behaviour"],
      ["(b) proceed after fixing specific defects", "SUPPORTED (recommended assessment)", "mandatory before comparison: S1 declaration, S2 cash identity and cash-settled metrics, S3 split of fiscal outcome, S4 anchor bridge; mandatory reporting: S5"],
      ["(c) currently not comparable", "NOT SUPPORTED", "identities pass (20 PASS, 0 FAIL after correction); structure is transparent enough that the listed defects are specific and bounded"]]
wcsv("Readiness.csv", ["option", "assessment", "basis"], RD)

# ---------- write results ----------
wcsv("Checks.csv", ["check", "status", "value", "tolerance", "note"], CH)
cs = collections.Counter(r[1] for r in CH)
print(dict(cs), len(CH))
