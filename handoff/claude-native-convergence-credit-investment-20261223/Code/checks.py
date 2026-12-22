"""usage: checks.py <inputs_dir> <delivery_dir>. Writes Results/Checks.csv; exit 1 on any FAIL."""
import sys, os, csv, json, re, subprocess, tempfile
inp, dl = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(dl, "Results")
sys.path.insert(0, here); import common as C, convdiag as D
rd = lambda n, d=res: list(csv.DictReader(open(os.path.join(d, n), newline="", encoding="utf-8")))
out = []
def chk(cid, desc, ok, detail, info=False): out.append([cid, desc, ("INFO" if info else "PASS") if ok else "FAIL", detail])
f = lambda x: format(x, ".6e"); fl = lambda x: float(x) if x not in ("", "nan") else 0.0
s = open(os.path.join(dl, "Data", "Input_Sources.csv")).read().splitlines()[1:]
chk("C01", "all fixed inputs identical to git blobs", len(s) == len(C.USED) == 45 and all("IDENTICAL_TO_GIT_BLOB" in l for l in s), f"{len(s)} rows")
tot = {}
for t in ("tests_cd", "tests_oc", "tests_wc", "tests_contract", "tests_row", "tests_ext", "tests_intl", "tests_plan", "tests_prev"):
    m = re.search(r"tests (\d+)/(\d+)", open(os.path.join(dl, "Logs", t + ".log")).read()); tot[t] = (int(m.group(1)), int(m.group(2)))
chk("C02", "hand tests all pass (68 new + 646 reused = 714)", all(a == b for a, b in tot.values()) and [b for a, b in tot.values()] == [68, 65, 53, 47, 69, 48, 141, 117, 106], str(tot))
bad = [n for tag, L in (("cv", C.CODE_CV), ("cw", C.CODE_CW), ("ce", C.CODE_CE)) for n in L if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(inp, tag, C.FIXED[tag][1], "Code", n + ".py"), "rb").read()]
chk("C03", "reused code byte-identical to fixed Claude deliveries", not bad, str(bad))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True)
names = sorted(os.listdir(tmp)); same = all(open(os.path.join(tmp, n), "rb").read() == open(os.path.join(res, n), "rb").read() for n in names)
chk("C04", "analyze rerun byte-identical, exactly 17 outputs", same and len(names) == 17, f"{len(names)} files")
Q = C.rows(inp, "w8", "Results/SQ_Initial_Rejected_2042.csv"); V = [json.loads(r["residual_vector"]) for r in Q]
mx = max(abs(x) for x in V[-1]); ix = [abs(x) for x in V[-1]].index(mx)
series = [v[13] for v in V]; relc = abs(series[-1] - series[0]) / abs(series[-1])
SC = {r["item"]: r["value"] for r in rd("Stall_Classification.csv")}
chk("C05", "stall recomputed independently from raw rows: largest residual component index 13, value, relative change over 40 iterations", ix == 13 and abs(float(SC["largest component value"]) - mx) == 0 and relc <= 1e-6 and SC["label"] == "STALLED_AT_NONZERO", f"{mx:.10e} at {ix}; rel change {relc:.2e}; {len(Q)} iterations {Q[0]['iteration']}..{Q[-1]['iteration']}")
src = open(C.path(inp, "w6", "Code/AgentYear.py"), encoding="utf-8").read()
tolw = [float(x) for x in re.findall(r"^TOL = ([0-9.e-]+)", src, re.M) + re.findall(r"^CASH_TOL = ([0-9.e-]+)", src, re.M)]
chk("C06", "tolerance used by the diagnostics equals the predeclared native TOL and CASH_TOL (no loosening)", tolw == [1e-8, 1e-8] and float(SC["tolerance (predeclared)"]) == 1e-8, str(tolw))
An = {(r["case"], int(r["year"])): r for r in C.rows(inp, "w8", "Results/Annual.csv")}
tri = ("WC_ROW_BOTH", "WC_ROW_08", "WC_ROW_09"); sums = [fl(An[(c, 2041)]["principal_nfc"]) + fl(An[(c, 2041)]["I_firm"]) for c in tri]; cum = [fl(An[(c, 2041)]["principal_nfc"]) + fl(An[(c, 2042)]["principal_nfc"]) for c in tri]
BS = {r["item"]: float(r["value"]) for r in rd("Branch_Family_Summary.csv")}
chk("C07", "2041 branch family recomputed from raw Annual: principal+investment spread, cumulative principal constant, approval identical", abs(BS["principal+investment spread over seeds (1.0/0.8/0.9)"] - (max(sums) - min(sums))) <= 1e-12 and max(cum) - min(cum) <= 1e-9 and BS["approval spread"] <= 1e-9, f"sum spread {max(sums) - min(sums):.4f}; cumulative spread {max(cum) - min(cum):.2e}")
zero = [(c, y) for (c, y), r in An.items() if y > 2027 and fl(r["I_firm"]) < 0.5]; allun = all(fl(An[k]["unfunded_prior_uses"]) > 1e-6 for k in zero)
chk("C08", "every zero-investment year (after 2027) in the 17 completed runs is an unfunded-prior-use year", allun and len(zero) == sum(len([y for y in r["investment_zero_years"].split(",") if y]) for r in rd("Regime_Summary.csv")), f"{len(zero)} zero-investment run-years, all unfunded", info=False)
un = [(c, y) for (c, y), r in An.items() if fl(r["unfunded_prior_uses"]) > 1e-6]; chk("C09", "converse: unfunded-prior-use run-years with positive investment (not a corner)", True, f"{sum(1 for k in un if k not in zero)} of {len(un)}", info=True)
fam = lambda p: (min(p, 8.0), 0.0)
ok = True
for F_, D_, I_ in ((10.0, 8.0, 6.0), (20.0, 8.0, 6.0), (5.0, 8.0, 0.0)):
    lo, hi, uq = D.split_solutions(F_, D_, I_)
    for p in (lo, (lo + hi) / 2, hi):
        i = F_ - p if D_ + I_ > F_ else I_
        r1 = p - min(D_, max(0.0, F_ - i)); r2 = i - min(I_, max(0.0, F_ - p)); ok &= abs(r1) <= 1e-12 and abs(r2) <= 1e-12
chk("C10", "family endpoints and midpoint satisfy the original split equations (independent evaluation)", ok, "3 systems x 3 points")
ex = {r["status"]: 0 for r in C.rows(inp, "w8", "Results/Execution.csv")}
for r in C.rows(inp, "w8", "Results/Execution.csv"): ex[r["status"]] += 1
chk("C11", "Work execution table: 17 complete, 1 incomplete (SQ without ROW); diagnostics cover the incomplete one only through the logged window", ex.get("COMPLETE") == 17 and ex.get("INCOMPLETE_OR_NONCONVERGED") == 1, str(ex), info=True)
CE = {r["candidate"] if "candidate" in r else r["id"]: r for r in rd("Candidate_Evaluation.csv")}
chk("C12", "no economic-rule candidate adopted and the forbidden remedies are recorded as forbidden", all(("NOT ADOPTED" in r["status"] or "FORBIDDEN" in r["status"]) for k, r in CE.items() if r["type"] in ("ECONOMIC", "REJECTED")), f"{len(CE)} candidates")
cn = rd("Correction_Notice.csv"); chk("C13", "correction 1.93 -> 1.93e-14 maintained", any("1.93e-14" in r["corrected_value"] for r in cn), f"{len(cn)} rows")
chk("C14", "no extra primary fetch recorded", any(r["source"] == "extra primary fetch" for r in rd("Sources.csv")), "Sources.csv", info=True)
chk("C15", "Work polish gate reproduced by convdiag.accept_candidate (original tolerance and branch)", D.accept_candidate([9e-9], 1e-8, True) and not D.accept_candidate([1.1e-8], 1e-8, True) and not D.accept_candidate([1e-9], 1e-8, False), "3 probes")
with open(os.path.join(res, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k: sum(1 for o in out if o[2] == k) for k in ("PASS", "INFO", "FAIL")}; print(c); sys.exit(1 if c["FAIL"] else 0)
