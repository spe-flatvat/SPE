"""Artificial tests.  Hand-computed expectations were written before the first run (see Logs/Checker_initial_notes.log)."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fin_reproduction as R
out = sys.argv[1] if len(sys.argv) > 1 else "Results"
T = []
def eq(id_, desc, got, exp, tol=1e-9):
    ok = (got is None and exp is None) or (got is not None and exp is not None and abs(got - exp) <= tol)
    T.append([id_, desc, "PASS" if ok else "FAIL", f"got={got} exp={exp}"])
def raises(id_, desc, fn, frag=""):
    try: fn(); T.append([id_, desc, "FAIL", "no exception"])
    except R.ReproductionError as e: T.append([id_, desc, "PASS" if frag in str(e) else "FAIL", str(e)])
def tr(id_, desc, v): T.append([id_, desc, "PASS" if v else "FAIL", ""])
# T01 free liquidity
eq("T01a", "free = 100 - 5 - 0.1*800 = 15", R.free_liquidity_screen(100, 5, 0.1, 800), 15.0)
eq("T01b", "None reserve proxy -> None", R.free_liquidity_screen(None, 5, 0.1, 800), None)
# T02 sequence, NFC then GOV : free 10, cost 0.2
s, pool = R.sequential_candidates(10, 100, [("NFC", 20), ("GOV", 40)], 0.2, 0.05)
eq("T02a", "NFC approved 20 (needs 4)", s[0]["approved"], 20.0); eq("T02b", "GOV approved 30 (6/0.2)", s[1]["approved"], 30.0)
eq("T02c", "GOV shortfall 10", s[1]["shortfall"], 10.0); tr("T02d", "GOV reason PARTIAL_LIQUIDITY", s[1]["reason"] == "PARTIAL_LIQUIDITY")
eq("T02e", "closing free liquidity 0", pool[0], 0.0)
# T03 reverse order
s2, p2 = R.sequential_candidates(10, 100, [("GOV", 40), ("NFC", 20)], 0.2, 0.05)
eq("T03a", "GOV first approved 40", s2[0]["approved"], 40.0); eq("T03b", "NFC then 10 (2/0.2)", s2[1]["approved"], 10.0)
eq("T03c", "liquidity used equal in both orders", sum(x["liq_used"] for x in s), sum(x["liq_used"] for x in s2))
# T04 rejection
s3, _ = R.sequential_candidates(0, 100, [("GOV", 5)], 0.2, 0.05)
tr("T04a", "zero pool rejects", s3[0]["reason"] == "REJECT_LIQUIDITY" and s3[0]["approved"] == 0.0); eq("T04b", "shortfall explicit 5", s3[0]["shortfall"], 5.0)
s4, _ = R.sequential_candidates(100, 0.5, [("GOV", 100)], 0.2, 0.05)
eq("T04c", "capital-limited approval 10", s4[0]["approved"], 10.0); tr("T04d", "reason PARTIAL_CAPITAL", s4[0]["reason"] == "PARTIAL_CAPITAL")
raises("T04e", "None pool raises", lambda: R.sequential_candidates(None, 1, [("A", 1)], 0.2, 0.05), "UNIDENTIFIED")
# T05 loan creation / repayment
c = R.loan_creation(10, 0.1, 0.05); eq("T05a", "creation reserves -0.5", c["d_reserves"], -0.5); eq("T05b", "creation free liquidity -1.5", c["d_free_liquidity"], -1.5); eq("T05c", "creation deposits +10", c["d_deposits"], 10.0)
p = R.loan_repayment(10, 0.1); eq("T05d", "repayment reserves unchanged", p["d_reserves"], 0.0); eq("T05e", "repayment free liquidity +1.0", p["d_free_liquidity"], 1.0); eq("T05f", "repayment deposits -10", p["d_deposits"], -10.0)
eq("T05g", "create then repay: free liquidity net -0.5 (leak only)", c["d_free_liquidity"] + p["d_free_liquidity"], -0.5)
# T06 rolls
eq("T06a", "reserve roll 288.5 + (-16.9) - 0.7 = 270.9", R.reserve_roll(288.5, -16.9, 0.7), 270.9, 1e-9)
eq("T06b", "deposit roll 100+10-4+3 = 109", R.deposit_roll(100, 10, 4, 3), 109.0); eq("T06c", "None other_net -> None", R.deposit_roll(100, 10, 4, None), None)
tr("T06d", "continuity ok", R.continuity(5.0, 5.0) is True); tr("T06e", "continuity break", R.continuity(5.0, 5.1) is False); tr("T06f", "continuity None", R.continuity(None, 5.0) is None)
# T07 insurer
inv = R.investable(20 + 0, 2, 4); eq("T07a", "investable 20-2-4 = 14", inv, 14.0)
eq("T07b", "purchase min(14,5,100)=5", R.insurer_purchase(14, 5, 100), 5.0); eq("T07c", "purchase willing 20 -> 14", R.insurer_purchase(14, 20, 100), 14.0)
eq("T07d", "remaining offer 3 -> 3", R.insurer_purchase(14, 20, 3), 3.0); eq("T07e", "investable floor at 0", R.investable(3, 2, 4), 0.0)
cl, st = R.custody_roll(20, 1, 5); eq("T07f", "custody close 20+1-5 = 16", cl, 16.0); tr("T07g", "policy cash unidentified flagged", st == "UNIDENTIFIED_POLICY_CASH")
cl2, st2 = R.custody_roll(20, 1, 5, premium_cash=3, benefit_cash=4); eq("T07h", "identified net -1 -> 15", cl2, 15.0); tr("T07i", "status identified", st2 == "IDENTIFIED_POLICY_CASH")
cl3, st3 = R.custody_roll(None, 1, 5); eq("T07j", "None opening -> None", cl3, None)
raises("T07k", "public SS scope refused", lambda: R.custody_roll(20, 1, 5, scope="PUBLIC_SS"), "public social-security")
# T08 ledger
def entries(): return [("deposit", 5.0, "DR"), ("loan", 5.0, "CR")]
L = R.ReproductionLedger(enabled=False); L.trial(("A", 2045), {"dep": 1.0}, entries(), {"dep": 2.0}); tr("T08a", "OFF commits nothing", L.commit() is False and not L.committed)
L = R.ReproductionLedger(enabled=True); L.trial(("A", 2045), {"dep": 1.0}, entries(), {"dep": 2.0}); tr("T08b", "ON commits", L.commit() is True)
raises("T08c", "same year twice rejected", lambda: L.trial(("A", 2045), {"dep": 2.0}, entries(), {"dep": 3.0}), "already committed")
raises("T08d", "opening != prior close rejected", lambda: L.trial(("A", 2046), {"dep": 2.5}, entries(), {"dep": 3.0}), "prior close")
L.trial(("A", 2046), {"dep": 2.0}, entries(), {"dep": 3.0}); tr("T08e", "continuous year accepted", L.commit() is True)
raises("T08f", "unbalanced entries rejected", lambda: L.trial(("A", 2047), {"dep": 3.0}, [("x", 1.0, "DR"), ("y", 2.0, "CR")], {"dep": 4.0}), "not balanced")
raises("T08g", "BOJ authority refused", lambda: L.trial(("A", 2047), {"dep": 3.0}, entries(), {"dep": 4.0}, boj_authority=True), "AUTO_UNDERWRITING")
L.trial(("B", 2045), {"dep": 1.0}, entries(), {"dep": 2.0}, counterfactual=True); raises("T08h", "counterfactual cannot commit", L.commit, "counterfactual")
L.discard(); tr("T08i", "discard clears trial", L._t is None)
# T09 non-additivity and shortfall identity
eq("T09a", "nonadditivity both - a - b", R.nonadditivity(10, 6, 7), -3.0)
eq("T09b", "approved + shortfall = requested", s[1]["approved"] + s[1]["shortfall"], 40.0)
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "Test_Results.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "description", "result", "detail"]); w.writerows(T)
n = sum(r[2] == "PASS" for r in T); print(f"{n}/{len(T)} PASS"); sys.exit(0 if n == len(T) else 1)
