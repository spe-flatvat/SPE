"""Hand vectors fixed BEFORE the first run (expected values derived by hand in comments)."""
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import waterfall as w
n = 0; bad = []
def eq(name, got, want, tol=1e-12):
    global n; n += 1
    if want is None: ok = got is None
    elif isinstance(want, (str, bool)): ok = got == want
    elif isinstance(want, list): ok = got == want
    else: ok = got is not None and abs(got - want) <= tol
    if not ok: bad.append((name, got, want))
# A. op 50, due 90, funds 200, wanted 140, credit cap 0.001
r = w.waterfall(50., 90., 200., 140., .001, "EXISTING")
eq("A_paid", r["paid"], 90.); eq("A_internal", r["internal"], 0.); eq("A_approved", r["approved"], .001); eq("A_invest", r["investment"], .001)
eq("A_short", r["shortfall"], 139.999); eq("A_deferred", r["deferred"], 0.)
r = w.waterfall(50., 90., 200., 140., .001, "MAINTENANCE_FIRST")   # maint=min(140,50)=50 -> paid=min(90,200,0)=0 ; deferred 90 ; internal 50 ; approved .001
eq("A2_paid", r["paid"], 0.); eq("A2_deferred", r["deferred"], 90.); eq("A2_internal", r["internal"], 50.); eq("A2_invest", r["investment"], 50.001); eq("A2_short", r["shortfall"], 89.999)
# B. op 200, due 90, funds 200, wanted 140, cap 0
r = w.waterfall(200., 90., 200., 140., 0., "EXISTING")             # internal 110, request 30, approved 0
eq("B_internal", r["internal"], 110.); eq("B_invest", r["investment"], 110.); eq("B_short", r["shortfall"], 30.)
r = w.waterfall(200., 90., 200., 140., 0., "MAINTENANCE_FIRST")    # maint 140 ; paid=min(90,200,60)=60 ; deferred 30 ; invest 140
eq("B2_paid", r["paid"], 60.); eq("B2_deferred", r["deferred"], 30.); eq("B2_invest", r["investment"], 140.); eq("B2_short", r["shortfall"], 0.)
# C. funds limit: op 100, due 90, funds 20, wanted 50, cap 0 -> paid 20, deferred 70, internal 80, invest min(50,80)=50
r = w.waterfall(100., 90., 20., 50., 0., "EXISTING")
eq("C_paid", r["paid"], 20.); eq("C_deferred", r["deferred"], 70.); eq("C_internal", r["internal"], 80.); eq("C_invest", r["investment"], 50.); eq("C_short", r["shortfall"], 0.)
# D. zero internal funds / zero credit
r = w.waterfall(0., 0., 0., 10., 0., "EXISTING"); eq("D_invest", r["investment"], 0.); eq("D_short", r["shortfall"], 10.)
# E. boundary op == due, and just above
r = w.waterfall(90., 90., 90., 10., 0., "EXISTING"); eq("E_internal", r["internal"], 0.); eq("E_invest", r["investment"], 0.)
r = w.waterfall(90.5, 90., 90., 10., 0., "EXISTING"); eq("E2_internal", r["internal"], .5); eq("E2_invest", r["investment"], .5)
# F. existing-rule regression vs fixed Work arithmetic: op 115 - principal 32 = 83
r = w.waterfall(115., 32., 1000., 10., 0., "EXISTING"); eq("F_internal", r["internal"], 83.)
# G. credit screen
a, b = w.credit_screen(133.56, .00104, 5568., float("inf")); eq("G_approved", a, .00104); eq("G_bind", b, "liquidity")
a, b = w.credit_screen(40., 52., 4760., float("inf")); eq("G2_approved", a, 40.); eq("G2_bind", b, "none")
a, b = w.credit_screen(100., 50., 30., float("inf")); eq("G3_approved", a, 30.); eq("G3_bind", b, "capital")
a, b = w.credit_screen(100., 50., 80., 20.); eq("G4_approved", a, 20.); eq("G4_bind", b, "borrower")
try: w.credit_screen(-1., 1., 1., 1.); neg = False
except ValueError: neg = True
n += 1
if not neg: bad.append(("G5_neg", neg, True))
# H. collapse scan: [100,98,0.001,90] threshold .7 -> index 2 ; None skipped
eq("H_scan", w.scan_collapse([100., 98., .001, 90.], .7), [2]); eq("H_scan_none", w.scan_collapse([100., None, 50., 60.], .7), [])
# I. delta decomposition: avail 95.5 -> 0 with op 100.2->56.7 and principal 4.7->91.5 : d_op=-43.5, d_prin=-86.8 (effect on avail +? ) ; shares of -(d_op)+(d_prin_increase)
d = w.avail_change_split(100.2, 4.7, 56.7, 91.5)   # raw change = (56.7-91.5)-(100.2-4.7)= -34.8-95.5 = -130.3 ; unclipped parts: op -43.5, principal -86.8
eq("I_op", d["op_part"], -43.5, 1e-9); eq("I_prin", d["principal_part"], -86.8, 1e-9); eq("I_raw", d["unclipped_change"], -130.3, 1e-9)
# J. conservation: paid + deferred = due when funds binding or not
for i, (op, due, funds) in enumerate([(50., 90., 200.), (200., 90., 20.), (0., 5., 0.)]):
    for mode in ("EXISTING", "MAINTENANCE_FIRST"):
        r = w.waterfall(op, due, funds, 30., 0., mode); n += 1
        if abs(r["paid"] + r["deferred"] - due) > 1e-12 or r["paid"] > funds + 1e-12 or r["investment"] > 30. + 1e-12: bad.append(("J", i, mode, r))
print(f"tests {n - len(bad)}/{n}")
for b in bad: print("FAIL", b)
sys.exit(1 if bad else 0)
