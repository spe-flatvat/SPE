"""Checks over stored Results. Usage: checks.py OUT_CSV"""
import csv, os, re, sys
import pandas as pd
outf = sys.argv[1]; R = os.path.dirname(os.path.abspath(outf)); here = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: pd.read_csv(os.path.join(R, n))
rows = []; add = lambda i, d, s, x: rows.append([i, d, s, x])
bi = rd("Byte_Identity.csv").set_index(["case_a", "case_b"])
def ident(a, b): r = bi.loc[(a, b)]; return r.byte_identical == r.csv_files == 85, f"{r.byte_identical}/{r.csv_files}"
o1, x1 = ident("M0B", "CR0"); o2, x2 = ident("M0B", "M0")
add("C01", "OFF regression after the code change: all switches OFF vs latest fixed baseline CR0 and vs previous-delivery M0 (85 CSV byte hashes)", "PASS" if o1 and o2 else "FAIL", f"CR0 {x1}; M0 {x2}")
o, x = ident("SQLB", "SQL"); add("C02", "Food-statute-only run after the change equals the previous delivery's SQL (the new code is inert when LTG is OFF)", "PASS" if o else "FAIL", x)
o, x = ident("SQLG2", "SQLG"); add("C03", "ON repeat (SQ + law + local grant) identical", "PASS" if o else "FAIL", x)
st = rd("Run_Status.csv"); s6 = st[st.case.isin(["M0B", "SQLB", "SQLG", "SQLG2", "FLG", "N3LG"])]
add("C04", "All six new cases accepted 2026-2055 (30 years), 85 CSV each", "PASS" if len(s6) == 6 and bool(((s6.first_year == 2026) & (s6.last_year == 2055) & (s6.years == 30) & (s6.csv_files == 85)).all()) else "FAIL", ";".join(f"{a}:{b}s" for a, b in zip(s6.case, s6.seconds)))
cc = rd("Constraint_Checks.csv"); cc = cc[cc.case.isin(s6.case)]
add("C05", "Bond issue identity <=1e-8; BOJ underwriting 0; new reserves 0", "PASS" if cc.max_issue_identity_gap.max() <= 1e-8 and cc.max_boj_underwriting.max() == 0 and cc.max_reserves_added.max() == 0 else "FAIL", f"gap {cc.max_issue_identity_gap.max():.1e}")
g = rd("Grant_Check.csv"); gi = g[g.year.isin([2027, 2028, 2029])]
gi = gi.assign(e=(gi.local_transfer_in_delta - gi.expected_grant_from_rule).abs()); em = gi.groupby("case").e.max()
add("C06", "Grant booked by the model equals the statutory rule 0.22 x (8% - statutory rate) on the household food base, 2027-2029: SQ and N3 <=1e-6 trn, F <=1e-4 trn (F's delta also holds second-round effects of its own base path); F's own lower rate is not compensated", "PASS" if em["SQLG"] <= 1e-6 and em["N3LG"] <= 1e-6 and em["FLG"] <= 1e-4 else "FAIL", "max " + "; ".join(f"{k} {v:.1e}" for k, v in em.items()))
add("C07", "Symmetric bilateral record: central transfer-out delta = local transfer-in delta in the grant years (<=1e-4 trn), i.e. eliminated on consolidation", "PASS" if gi.symmetry_gap.abs().max() <= 1e-4 else "FAIL", f"max {gi.symmetry_gap.abs().max():.1e}")
d = rd("Annual_Differences.csv"); gd = lambda c, v, y: float(d[(d.comparison == c) & (d.variable == v) & (d.year == y)].difference.iloc[0])
ok = all(abs(gd(c, "NL_GOV", y)) <= 0.01 for c in ("local grant effect on SQ", "local grant effect on F", "local grant effect on N3") for y in (2027, 2028, 2029))
add("C08", "General-government net lending is not changed by the grant in 2027-2029 (|diff|<=0.01 trn; the intergovernmental transfer is net zero, only second-round interest remains)", "PASS" if ok else "FAIL", "SQ " + "/".join(f"{gd('local grant effect on SQ','NL_GOV',y):.4f}" for y in (2027, 2028, 2029)))
ok = all(abs(gd(c, "real_gdp", y)) <= 0.001 for c in ("local grant effect on SQ", "local grant effect on F", "local grant effect on N3") for y in (2027, 2028, 2029, 2030))
add("C09", "No real-GDP effect from the grant in the grant years (|diff|<=0.001), as expected of a net-zero intergovernmental transfer", "PASS" if ok else "FAIL", "2027-2030")
ok = gd("local grant effect on SQ", "LOCAL_balance", 2027) > 0 and gd("local grant effect on SQ", "CENTRAL_balance", 2027) < 0 and abs(gd("local grant effect on SQ", "LOCAL_balance", 2027) + gd("local grant effect on SQ", "CENTRAL_balance", 2027)) < 0.01
add("C10", "Local balance improves and central balance worsens by the same amount (2027)", "PASS" if ok else "FAIL", f"local {gd('local grant effect on SQ','LOCAL_balance',2027):.4f}, central {gd('local grant effect on SQ','CENTRAL_balance',2027):.4f}")
ll = rd("Local_Loss_Coverage.csv"); ll = ll[ll.year.isin([2027, 2028, 2029])]
add("C11", "Grant covers the model's own local consumption-tax loss at 100.5-101.7% (statutory 22% share vs model scope share about 21.6%)", "INFO", "ratio " + "/".join(f"{x:.4f}" for x in ll.grant_over_loss))
sl = rd("Support_Ledger_Annual.csv")
inside = sl[sl.year.isin([2027, 2028])]; outside = sl[~sl.year.isin([2027, 2028])]
ok = bool(((inside.consolidated_net_outlay - inside.support_total).abs() < 1e-12).all()) and bool((outside.support_total == 0).all()) and bool((inside.central_to_municipality + inside.prefecture_to_municipality + inside.municipality_own_funds_residual - inside.support_total).abs().max() < 1e-12)
add("C12", "Support-payment ledger: consolidated net outlay = payment to households once, inter-government flows cancel, zero outside 2027-2028, funding chain sums to the payment", "PASS" if ok else "FAIL", f"{len(sl)} rows")
ns = rd("Native_Scan.csv"); add("C13", "No F-specific rebate or support item exists in any native run (so no double counting arises in the runs; overlap is identified in the ledger, never offset)", "PASS" if int(ns.transaction_rows_with_rebate_or_support_item.sum()) == 0 and int(ns.policy_tax_rebate_columns.sum()) == 0 else "FAIL", f"{len(ns)} cases scanned")
patch = open(os.path.join(here, "native_overlay", "Overlay.patch"), encoding="utf-8").read()
touched = [l for l in patch.splitlines() if l[:1] in "+-" and re.search(r"1e-8|1800|CASH_TOL|PRICE_TOL", l)]
add("C14", "Overlay does not touch tolerances or the 1800 iteration ceiling", "PASS" if not touched else "FAIL", f"{len(touched)} matching lines")
add("C15", "Support payment is an accounting ledger only: no feedback to household income, consumption or GDP (limited STOP: amounts are ordinance-delegated; household income closure sits in the pinned engine)", "INFO", "Report section 5")
add("C16", "Scenario amounts 0.60 / 0.85 trn (2027, 2028) and national share 2/3 or 1 are ARTIFICIAL sensitivity values from public statements, not adopted; fiscal year 2029+ (本格導入) is not computed (STOP)", "INFO", "Policy_Assumptions")
add("C17", "Local grant: collection-handling cost deduction is unidentified and set to 0 (flagged, parameter SPE_M23_LTG_COST); second-round differences after 2029 (<=0.003 trn) come from central interest, not from the grant", "INFO", "see Report")
add("C18", "F cash 15 2051 limited STOP: native run of that case not executed", "INFO", "not run")
with open(outf, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(rows)
for r in rows: print(r[0], r[2], r[3][:120])
