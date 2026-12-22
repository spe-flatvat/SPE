"""Hand vectors fixed BEFORE the first run (derived by hand in comments)."""
import sys, math
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import gdp_dep as g
n = 0; bad = []
def eq(name, got, want, tol=1e-12):
    global n; n += 1
    ok = (got is None and want is None) or (got is not None and want is not None and abs(got - want) <= tol)
    if not ok: bad.append((name, got, want))
# 1: K=K0, tech=1, labor 1 -> capacity 580; inverse -> 1
eq("cap_base", g.capacity_value(1000., 1., 1., 1000.), 580.)
eq("inv_base", g.implied_labor_index(580., 1000., 1., 1000.), 1.)
# 2: e=.5, K=4K0 -> sqrt(4)=2 -> 1160 ; L=4 -> 580*2*2=2320
eq("cap_k4", g.capacity_value(4000., 1., 1., 1000., .5), 1160.)
eq("inv_k4", g.implied_labor_index(1160., 4000., 1., 1000., .5), 1.)
eq("inv_k4_l4", g.implied_labor_index(2320., 4000., 1., 1000., .5), 4.)
# 3: tech .9 -> 580*.9=522 at K=K0,L=1
eq("cap_tech", g.capacity_value(1000., .9, 1., 1000.), 522.)
eq("inv_tech", g.implied_labor_index(522., 1000., .9, 1000.), 1.)
# 4: invalid input -> None (unidentified, not zero)
eq("inv_none", g.implied_labor_index(None, 1., 1., 1.), None)
eq("inv_nonpos", g.implied_labor_index(580., 0., 1., 1.), None)
# 5: log decomposition e=.5, Ka=4Kb, La=Lb, Ya=2Yb -> dlnY=ln2, capital=.5*ln4=ln2, labor 0, other 0
d = g.log_decomp(2., 4., 1., 1., 1., 1., .5)
eq("ld_dlnY", d["dlnY"], math.log(2)); eq("ld_cap", d["capital"], math.log(2)); eq("ld_lab", d["labor"], 0.); eq("ld_oth", d["other"], 0.)
# 6: labor only: La=Lb*e^2, e=.5: labor = .5*2 = 1 ; Ya=Yb*e^1
d = g.log_decomp(math.e, 1., math.e ** 2, 1., 1., 1., .5)
eq("ld2_lab", d["labor"], 1.); eq("ld2_oth", d["other"], 0., 1e-15)
# 7: demand part: Ya=.9, Yb=1 with same K,L -> other = ln .9
d = g.log_decomp(.9, 1., 1., 1., 1., 1., .5); eq("ld3_oth", d["other"], math.log(.9))
# 8: level decomposition: ca=100,ya=90 (r=.9); cb=80,yb=80 (r=1) -> dY=10; supply=20*1=20; demand=80*(-.1)=-8; inter=20*(-.1)=-2; sum=10
d = g.level_decomp(90., 100., 80., 80.)
eq("lv_dY", d["dY"], 10.); eq("lv_s", d["supply"], 20.); eq("lv_d", d["demand"], -8.); eq("lv_i", d["interaction"], -2.)
eq("lv_sum", d["supply"] + d["demand"] + d["interaction"], d["dY"])
# 9: capital roll: 1000*(1-.1)+150 = 1050 ; with damage 20 repair 5 -> 1035
eq("roll", g.capital_roll(1000., .1, 150.), 1050.); eq("roll_dr", g.capital_roll(1000., .1, 150., 20., 5.), 1035.)
# 10: k diff: dep .1; dform=[10,0,0]
eq("kd_t3_a", g.k_diff_from_formation([10, 0, 0], .1, 3), 8.1)
eq("kd_t3_b", g.k_diff_from_formation([0, 10, 0], .1, 3), 9.)
eq("kd_t1", g.k_diff_from_formation([10], .1, 1), 10.)
eq("kd_t0", g.k_diff_from_formation([10], .1, 0), 0.)
# 11: adverse classifier
for nm, a, b in [("adv1", g.adverse(-.5, True, .01), "ADVERSE"), ("adv2", g.adverse(.5, True, .01), "FAVOURABLE"),
                 ("adv3", g.adverse(.005, True, .01), "NONE"), ("adv4", g.adverse(None, True, .01), "UNID"),
                 ("adv5", g.adverse(.5, False, .01), "ADVERSE"), ("adv6", g.adverse(-.5, False, .01), "FAVOURABLE")]:
    n += 1
    if a != b: bad.append((nm, a, b))
# 12: demand margin: desired 650, cap 600 -> 50/600 ; desired 540 -> -0.1 ; None -> None
eq("dm1", g.demand_margin(650., 600.), 50. / 600.); eq("dm2", g.demand_margin(540., 600.), -.1)
eq("dm3", g.demand_margin(None, 600.), None); eq("dm4", g.demand_margin(650., 0.), None)
for nm, a, b in [("bb1", g.binding_branch(650., 600.), "CAPACITY"), ("bb2", g.binding_branch(600., 600.), "CAPACITY"),
                 ("bb3", g.binding_branch(599., 600.), "DEMAND"), ("bb4", g.binding_branch(None, 600.), None)]:
    n += 1
    if a != b: bad.append((nm, a, b))
print(f"tests {n - len(bad)}/{n}")
for b in bad: print("FAIL", b)
sys.exit(1 if bad else 0)
