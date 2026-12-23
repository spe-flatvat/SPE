"""Hand vectors fixed BEFORE first run of ssalloc.py. usage: python3 -I -B tests_ss.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ssalloc as S
n = ok = 0
def t(name, got, exp, tol=1e-9):
    global n, ok; n += 1
    good = (got == exp) if (exp is None or isinstance(exp, (bool, str, dict, tuple, list))) else (got is not None and abs(got - exp) <= tol)
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn, exc=ValueError):
    global n, ok; n += 1
    try: fn()
    except exc: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# split of non-market outlay into identified (<= identified G) and excess
t("x1 within G", S.split_outlay(10.0, 12.0), dict(identified=10.0, excess=0.0)); t("x2 above G", S.split_outlay(15.0, 12.0), dict(identified=12.0, excess=3.0)); t("x3 zero G", S.split_outlay(4.0, 0.0), dict(identified=0.0, excess=4.0)); t("x4 zero outlay", S.split_outlay(0.0, 5.0), dict(identified=0.0, excess=0.0))
raises("x5 negative", lambda: S.split_outlay(-1.0, 1.0)); raises("x6 nan", lambda: S.split_outlay(float("nan"), 1.0))
# excess allocation: only by an explicit rule; never by population ratio automatically
t("e1 unallocated memo", S.allocate_excess(3.0, "UNALLOCATED"), dict(allocated={}, unallocated=3.0, cash_created=0.0))
t("e2 observed shares", S.allocate_excess(3.0, "OBSERVED_SHARE", {"OTH": 1.0}), dict(allocated={"OTH": 3.0}, unallocated=0.0, cash_created=0.0))
q = S.allocate_excess(10.0, "OBSERVED_SHARE", {"OTH": 0.25, "MED": 0.75}); t("e3 split", (q["allocated"]["OTH"], q["allocated"]["MED"]), (2.5, 7.5))
raises("e4 shares not summing", lambda: S.allocate_excess(3.0, "OBSERVED_SHARE", {"OTH": 0.5})); raises("e5 shares missing", lambda: S.allocate_excess(3.0, "OBSERVED_SHARE")); raises("e6 population ratio forbidden", lambda: S.allocate_excess(3.0, "POPULATION_RATIO", {"OTH": 1.0}))
t("e7 artificial label", S.allocate_excess(3.0, "ARTIFICIAL_SHARE", {"OTH": 1.0})["label"], "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED"); raises("e8 unknown scheme", lambda: S.allocate_excess(3.0, "OBSERVED_SHARE", {"XXX": 1.0}))
t("e9 zero excess", S.allocate_excess(0.0, "OBSERVED_SHARE", {"OTH": 1.0})["allocated"], {"OTH": 0.0})
# scheme settlement: own deposit + financing + receipts only; current dues pro rata, then old unpaid oldest first
r = S.scheme_settle(2.0, 1.0, 7.0, dict(cash_benefit=4.0, inkind=4.0, admin=2.0), [(2038, 3.0), (2039, 1.0)])
t("s1 pool", r["pool"], 10.0); t("s2 current paid", r["current_paid"], 10.0); t("s3 old paid none", r["old_paid"], 0.0); t("s4 current unpaid", r["current_unpaid"], 0.0); t("s5 old unpaid kept", r["old_unpaid_by_year"], [(2038, 3.0), (2039, 1.0)]); t("s6 closing", r["closing_deposit"], 0.0)
r = S.scheme_settle(0.0, 0.0, 5.0, dict(cash_benefit=4.0, inkind=4.0, admin=2.0), []); t("s7 pro rata cash benefit", r["paid_by_kind"]["cash_benefit"], 2.0); t("s8 pro rata inkind", r["paid_by_kind"]["inkind"], 2.0); t("s9 unpaid current", r["current_unpaid"], 5.0); t("s10 deposit zero", r["closing_deposit"], 0.0)
r = S.scheme_settle(0.0, 0.0, 30.0, dict(cash_benefit=4.0, inkind=4.0, admin=2.0), [(2038, 3.0), (2039, 4.0)]); t("s11 old paid", r["old_paid"], 7.0); t("s12 closing surplus", r["closing_deposit"], 13.0); t("s13 no old unpaid", r["old_unpaid_by_year"], [])
r = S.scheme_settle(0.0, 0.0, 12.0, dict(cash_benefit=4.0, inkind=4.0, admin=2.0), [(2038, 3.0), (2039, 4.0)]); t("s14 old partially paid oldest first", r["old_unpaid_by_year"], [(2038, 1.0), (2039, 4.0)]); t("s15 old paid", r["old_paid"], 2.0)
r = S.scheme_settle(-3.0, 1.0, 1.0, dict(cash_benefit=10.0, inkind=0.0, admin=0.0), []); t("s16 negative opening deposit never spendable", r["pool"], 2.0)
for args in ((5.0, 0.0, 3.0, dict(cash_benefit=2.0, inkind=9.0, admin=1.0), [(2038, 2.5)]), (0.0, 2.0, 0.5, dict(cash_benefit=7.0, inkind=0.0, admin=0.0), [(2037, 1.0)])):
    r = S.scheme_settle(*args); t("s17 funds identity", r["current_paid"] + r["old_paid"] + r["closing_deposit"], r["pool"])
raises("s18 negative dues", lambda: S.scheme_settle(0.0, 0.0, 1.0, dict(cash_benefit=-1.0, inkind=0.0, admin=0.0), [])); raises("s19 missing kind", lambda: S.scheme_settle(0.0, 0.0, 1.0, dict(cash_benefit=1.0), []))
# no double counting: in-kind purchase split between domestic producers and imports
t("m1 split", S.inkind_split(10.0, 0.3), dict(producers=7.0, import_content=3.0)); raises("m2 share range", lambda: S.inkind_split(10.0, 1.2))
a = S.ImportRegistry(); t("m3 first", a.add("SS_MED_2040_inkind", 3.0), 3.0); raises("m4 duplicate import line", lambda: a.add("SS_MED_2040_inkind", 3.0)); t("m5 total", a.total(), 3.0)
# household cash income never includes in-kind benefits
t("h1 cash only", S.household_cash([("cash_benefit", 5.0), ("inkind_market", 3.0)]), 5.0)
# inter-scheme transfers need a legal basis
raises("t1 no basis", lambda: S.scheme_transfer("MED", "LTC", 1.0, None), PermissionError); t("t2 same scheme ok", S.scheme_transfer("MED", "MED", 1.0, None), 1.0); t("t3 with basis", S.scheme_transfer("GOV", "MED", 2.0, "STATUTORY_TRANSFER"), 2.0); raises("t4 negative", lambda: S.scheme_transfer("GOV", "MED", -1.0, "STATUTORY_TRANSFER"))
# reserve use: needs legally usable amount AND finite buyer budget
t("r1 default none", S.reserve_use(5.0, 0.0, 0.0), 0.0); t("r2 usable but no buyer", S.reserve_use(5.0, 3.0, 0.0), 0.0); t("r3 limited by shortfall", S.reserve_use(2.0, 3.0, 9.0), 2.0); t("r4 limited by usable", S.reserve_use(5.0, 3.0, 9.0), 3.0); t("r5 limited by buyer", S.reserve_use(5.0, 3.0, 1.0), 1.0)
# funding from forbidden sources
raises("f1 CLR residual", lambda: S.fund_from("CLR_RESIDUAL", 1.0), PermissionError); raises("f2 arbitrary government补填", lambda: S.fund_from("GOV_ARBITRARY", 1.0), PermissionError); raises("f3 central bank", lambda: S.fund_from("BOJ_AUTOMATIC", 1.0), PermissionError); t("f4 own receipts ok", S.fund_from("OWN_RECEIPTS", 1.0), 1.0)
# closing deposit identity, negative never tolerated silently
t("c1 closing", S.close_deposit(2.0, 8.0, 7.0), 3.0); raises("c2 negative closing", lambda: S.close_deposit(0.0, 1.0, 2.0))
# trial discard / single commit
L = S.TrialLedger(); L.stage("T1", [("A", 1.0)]); L.stage("T2", [("B", 2.0)]); L.discard(); t("l1 discard leaves nothing", L.committed(), []); L.stage("T3", [("A", 1.0)]); L.commit(); t("l2 committed once", L.committed(), [("A", 1.0)]); raises("l3 second commit of same id", lambda: L.stage("T3", [("A", 1.0)]), PermissionError); raises("l4 commit without stage", lambda: L.commit())
# OFF regression: module has no side effect and an explicit switch
t("o1 default off", S.ENABLED, False)
# consolidation: government transfer paid equals scheme receipt, eliminated in consolidated public sector
t("k1 eliminated", S.consolidate_transfers([("GOV", "MED", 3.0), ("GOV", "LTC", 2.0)], paid_by_gov=5.0), dict(received=5.0, eliminated=5.0, gap=0.0)); raises("k2 mismatch", lambda: S.consolidate_transfers([("GOV", "MED", 3.0)], paid_by_gov=5.0))
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
