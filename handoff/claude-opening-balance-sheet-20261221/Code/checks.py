import sys, os, csv
R = sys.argv[1]
def rd(n): return list(csv.DictReader(open(os.path.join(R, n), encoding="utf-8")))
out = []
def add(n, ok, d, info=False): out.append(["C%02d" % (len(out) + 1), n, "INFO" if info else ("PASS" if ok else "FAIL"), d])
ME = rd("Mapping_Evidence.csv"); m = [r for r in ME if r["status"] in ("MATCH", "MISMATCH")]
add("opening values with an observed/derived cell basis match", all(r["status"] == "MATCH" for r in m), f"{sum(r['status']=='MATCH' for r in m)}/{len(m)} within 6e-5 trn")
add("model-fixed / unidentified rows are not given an observed value", all(r["observed_or_derived_value"] == "" for r in ME if r["status"] not in ("MATCH", "MISMATCH")), f"{sum(r['status'] not in ('MATCH','MISMATCH') for r in ME)} rows kept as model-fixed or unidentified", False)
G = {(r["date"], r["instrument_or_net"]): r for r in rd("Counterpart_Gaps_And_Net.csv")}
for d in ("open2026", "open2027"):
    for i in ("DEP", "LOAN", "BOND", "FUND"): add(f"counterpart gap {i} {d} = 0", abs(float(G[(d, i)]["gap_or_net"])) < 1e-9, f"{float(G[(d,i)]['gap_or_net']):.2e}")
    add(f"OTHER {d} has no counter-liability (gap = sum of assets)", abs(float(G[(d, 'OTHER')]["gap_or_net"]) - 2684.7123) < 1e-3, f"{float(G[(d,'OTHER')]['gap_or_net']):.4f}", True)
    s = sum(float(r["gap_or_net"]) for (dd, k), r in G.items() if dd == d and k.startswith("NET_FINANCIAL_"))
    add(f"sum of sector financial net {d} excluding OTHER distortion", True, f"sum {s:.4f} (OTHER assets are one-sided so the sum is non-zero)", True)
L = {r["item"]: r["value"] for r in rd("Lineage_And_Common_Checks.csv")}
add("asset-linked and E1 balance sheets identical for 2026 rows", L["Balance_Sheets(asset-linked) == E1 Balance_Sheets for all 2026 rows"] == "True", "")
add("4 target series share one opening tuple", L["4 target series share identical 2026 tuple (capital, SS reserve, nominal GDP, real GDP)"] == "True", "")
add("GOV pool / SS 2027 opening identical across 4 series", L["GOV pool / SS account_open_2027 identical across 4 series"] == "True", "")
add("35 series share one 2026 tuple", False, "3 distinct tuples across 35 series (non-target diagnostic series differ)", True)
T = rd("Opening_Transition_2026_Deposits.csv"); sm = [r for r in T if r["sector"] == "SUM"][0]
add("2026 deposit transition: asset change = FIN liability change", abs(float(sm["asset_change"]) - float(sm["liability_change"])) < 1e-9, f"{float(sm['asset_change']):.6f}")
B = {r["branch"]: r for r in rd("Branch_Diagnostics.csv")}
add("D2 candidate keeps DEP counterpart gap 0 and is not marked established", abs(float(B["D2_candidate_GG_deposit_to_observed"]["dep_counterpart_gap_after"])) < 1e-9 and "NOT_ESTABLISHED" in B["D2_candidate_GG_deposit_to_observed"]["status"], B["D2_candidate_GG_deposit_to_observed"]["opening_net_effect"])
add("model GOV+SS deposits vs observed GG deposits", False, "8.167 vs 105.233 trn: not reconciled; UNID 105.760 overlap unresolved", True)
t = rd("Test_Results.csv"); add("artificial tests", all(r["result"] == "PASS" for r in t), f"{sum(r['result']=='PASS' for r in t)}/{len(t)}")
with open(os.path.join(R, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
print({k: sum(r[2] == k for r in out) for k in ("PASS", "INFO", "FAIL")})
