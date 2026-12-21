"""Artificial tests; hand vectors fixed BEFORE the first run.  usage: tests.py <out_csv>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fin_underwriting as U
R = []
def t(name, e, g, tol=1e-9):
    ok = (abs(e - g) <= tol) if isinstance(e, (int, float)) and isinstance(g, (int, float)) and not isinstance(e, bool) else e == g
    R.append([name, e, g, "PASS" if ok else "FAIL"])
def raises(name, f):
    try: f(); R.append([name, "UnderwritingError", "no error", "FAIL"])
    except U.UnderwritingError: R.append([name, "UnderwritingError", "UnderwritingError", "PASS"])
# T1 liquidity (deposits are liabilities, not free funds)
a = U.free_liquidity(100, 10, 0.15, 400); t("T01 raw", 30.0, a["raw"]); t("T01 free", 30.0, a["free"]); t("T01 capacity", 150.0, a["capacity"])
b = U.free_liquidity(100, 10, 0.15, 700); t("T01b raw negative", -15.0, b["raw"]); t("T01b free", 0.0, b["free"]); t("T01b capacity", 0.0, b["capacity"])
raises("T01c negative reserves", lambda: U.free_liquidity(-1, 0, 0.15, 1))
# T2 reject
o = U.bank_order(43.187, 0.0, 10.0); t("T02 approved", 0.0, o["approved"]); t("T02 reason", "REJECT_LIQUIDITY", o["reason"]); t("T02 required", 8.6374, o["required_liq"]); t("T02 margin", -8.6374, o["margin_liq"]); t("T02 shortfall", 43.187, o["shortfall"])
# T3 partial liquidity (capacity exactly 8.0 / 0.2 = 40)
o = U.bank_order(44.0, 8.0, 10.0); t("T03 approved", 40.0, o["approved"]); t("T03 reason", "PARTIAL_LIQUIDITY", o["reason"]); t("T03 liq_used", 8.0, o["liq_used"]); t("T03 shortfall", 4.0, o["shortfall"]); t("T03 margin", -0.8, o["margin_liq"])
# T4 partial capital (0.2/0.0371)
o = U.bank_order(10.0, 100.0, 0.2); t("T04 approved", 0.2 / 0.0371, o["approved"]); t("T04 reason", "PARTIAL_CAPITAL", o["reason"]); t("T04 liq_used", 0.2 / 0.0371 * 0.2, o["liq_used"])
# T5 approved
o = U.bank_order(5.0, 100.0, 100.0); t("T05 approved", 5.0, o["approved"]); t("T05 reason", "APPROVED", o["reason"]); t("T05 liq", 1.0, o["liq_used"]); t("T05 cap", 5.0 * 0.0371, o["cap_used"])
# T6 finite pool
t("T06 use", 4.0, U.finite_pool_use(10, 4)[0]); t("T06 left", 6.0, U.finite_pool_use(10, 4)[1]); t("T06b use", 10.0, U.finite_pool_use(10, 12)[0]); t("T06b left", 0.0, U.finite_pool_use(10, 12)[1])
# T7 timing invariance of a finite pool
def run(seq, pool=25.0):
    out = []
    for d in seq: u, pool = U.finite_pool_use(pool, d); out.append(u)
    return out
A, B = run([11.68, 12.26, 40.0]), run([1.017, 11.73, 40.0]); t("T07 cum A", 25.0, sum(A)); t("T07 cum B", 25.0, sum(B)); t("T07 A third year", 1.06, A[2]); t("T07 B third year", 12.253, B[2])
# T8 bank rejected, insurer binding: 46.723 - 3.536 - 11.679 = 31.508
r = U.underwrite_year(46.723, 3.536, 0.0, 0.0, 10.0, 11.679)
t("T08 bank", 0.0, r["bank"]); t("T08 ins", 11.679, r["ins"]); t("T08 settled", 15.215, r["settled"]); t("T08 unabsorbed", 31.508, r["unabsorbed"]); t("T08 bank reason", "REJECT_LIQUIDITY", r["bank_reason"]); t("T08 ins binding", True, r["ins_binding"])
t("T08 entries balanced", True, U.balanced(r["entries"]))
t("T08 GOV bond liability = settled", 15.215, sum(e[3] for e in r["entries"] if e[0] == "GOV" and e[1] == "BOND"), 1e-9)
# T9 bank partial then insurer completes: offer 46, hh 2, free_liq 8 (cap 40), ins 10 -> bank 40, ins 4, unabsorbed 0
r = U.underwrite_year(46.0, 2.0, 0.0, 8.0, 10.0, 10.0); t("T09 bank", 40.0, r["bank"]); t("T09 ins", 4.0, r["ins"]); t("T09 unabsorbed", 0.0, r["unabsorbed"]); t("T09 bank reason", "PARTIAL_LIQUIDITY", r["bank_reason"]); t("T09 ins pool left", 6.0, r["ins_pool_left"])
t("T09 FIN deposit created = bank purchase", 40.0, sum(e[3] for e in r["entries"] if e[0] == "FIN" and e[1] == "DEP"))
# T10 insurer pool 1 -> unabsorbed 1 (46-2-40-1=3)
r = U.underwrite_year(46.0, 2.0, 0.0, 8.0, 10.0, 1.0); t("T10 unabsorbed", 3.0, r["unabsorbed"]); t("T10 ins binding", True, r["ins_binding"])
# T11 central bank automatic underwriting forbidden
raises("T11 BOJ authority", lambda: U.underwrite_year(10, 1, 0, 100, 100, 5, boj_authority=True))
# T12 counterfactual relaxations
r0 = U.underwrite_year(46.723, 3.536, 0.0, 0.0, 10.0, 11.679)
rb = U.underwrite_year(46.723, 3.536, 0.0, 0.0, 10.0, 11.679, relax_bank=10.0); ri = U.underwrite_year(46.723, 3.536, 0.0, 0.0, 10.0, 11.679, relax_ins=50.0)
rboth = U.underwrite_year(46.723, 3.536, 0.0, 0.0, 10.0, 11.679, relax_bank=10.0, relax_ins=50.0)
t("T12 bank relax 10: unabsorbed", 21.508, rb["unabsorbed"]); t("T12 ins relax 50: unabsorbed", 0.0, ri["unabsorbed"]); t("T12 both: unabsorbed", 0.0, rboth["unabsorbed"]); t("T12 counterfactual flag", True, rb["counterfactual"]); t("T12 no entries", [], rb["entries"])
eb, ei, eboth = rb["unabsorbed"] - r0["unabsorbed"], ri["unabsorbed"] - r0["unabsorbed"], rboth["unabsorbed"] - r0["unabsorbed"]
t("T12 effect bank", -10.0, eb); t("T12 effect ins", -31.508, ei); t("T12 effect both", -31.508, eboth); t("T12 non-additivity", 10.0, U.nonadditivity(eboth, eb, ei))
t("T12b non-additivity example", 31.508, U.nonadditivity(-31.508, -31.508, -31.508))
# T13 unidentified capacity is never 0 / unlimited
o = U.bank_order(5.0, None, 10.0); t("T13 approved None", None, o["approved"]); t("T13 reason", "UNIDENTIFIED", o["reason"]); raises("T13b placement not computable", lambda: U.underwrite_year(10, 1, 0, None, 10, 5))
# T14 unraised separation
u = U.unraised(12.909, 31.508); t("T14 total", 44.417, u["total"]); t("T14 automatic funding", 0.0, u["automatic_funding"])
# T15 ledger
L = U.UnderwritingLedger(enabled=False); L.trial(2045, U.underwrite_year(46.0, 2.0, 0.0, 8.0, 10.0, 10.0)); t("T15 OFF commit False", False, L.commit()); t("T15 OFF nothing committed", {}, L.committed)
L = U.UnderwritingLedger(enabled=True); L.trial(2045, U.underwrite_year(46.0, 2.0, 0.0, 8.0, 10.0, 10.0)); t("T15 ON commit", True, L.commit()); raises("T15 year twice", lambda: L.trial(2045, r0))
L.trial(2046, rb); raises("T15 counterfactual commit", L.commit); L.discard(); raises("T15 commit without trial", L.commit)
L.trial(2046, r0); t("T15 2046 commit", True, L.commit()); t("T15 committed years", [2045, 2046], sorted(L.committed))
# T16 entries
t("T16 FIN entries balanced", True, U.balanced(U.entries_for("FIN", 7.0))); t("T16 HH entries balanced", True, U.balanced(U.entries_for("HH", 3.0))); raises("T16 negative", lambda: U.entries_for("HH", -1.0))
# T17 debt gap identity (hand vector)
d = U.gap_decomposition([100, 110, 115], [100, 112, 122], [0, -5, -6], [0, -4, -6], [0, 3, 1], [0, 1, 2]); t("T17 gap t1", -2.0, d[0]["gap"]); t("T17 gap t2", -7.0, d[1]["gap"]); t("T17 d_need t2", -6.0, d[1]["d_need"])
# T18 NFC capacity before banks
r = U.underwrite_year(20.0, 3.0, 2.0, 100.0, 100.0, 5.0); t("T18 hh", 3.0, r["hh"]); t("T18 nfc", 2.0, r["nfc"]); t("T18 bank", 15.0, r["bank"]); t("T18 ins", 0.0, r["ins"])
with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["test", "expected", "got", "result"]); w.writerows(R)
n = sum(x[3] == "PASS" for x in R); print(f"{n}/{len(R)} PASS"); sys.exit(0 if n == len(R) else 1)
