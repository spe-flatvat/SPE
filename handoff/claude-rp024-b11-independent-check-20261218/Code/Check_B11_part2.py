"""Part 2: renewal-priority (reallocation) rule re-derived from ledger columns; uniform comparison.
Usage: Check_B11_part2.py T OUT"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, OUT = sys.argv[1], sys.argv[2]
K0 = 2.8387741187228124 * 580; DELTA = 0.07790225103535901
agg = {}
def acc(i, name, a, b, atol=TOL_ABS, rtol=TOL_REL):
    ok, mx, n = close(a, b, atol, rtol); s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0, bad=0))
    s["ok"] &= ok; s["mx"] = max(s["mx"], mx); s["n"] += n
def flag(i, name, cond, detail=""):
    s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0, bad=0)); c = np.asarray(cond, bool).ravel(); s["n"] += c.size
    if not c.all(): s["ok"] = False; s["bad"] += int((~c).sum())
info = dict(n_rows=0, n_transfer=0, n_room_binds=0, n_wear_binds=0, n_order_binds=0, n_donor_binds=0, sumtr=0.0)
for p in PATHS:
    for r in RISKS:
        A = pd.read_csv(f"{T}/Annual/{p}__B113_reallocation__{r}.csv"); I = pd.read_csv(f"{T}/Investment/B113_reallocation__{p}__{r}.csv")
        L = pd.read_csv(f"{T}/Allocation/B113_reallocation__{p}__{r}.csv")
        U = pd.read_csv(f"{T}/Annual/{p}__B113_uniform__{r}.csv"); IU = pd.read_csv(f"{T}/Investment/B113_uniform__{p}__{r}.csv")
        m = I.year > 2026
        fill = I.delivery_ratio; ident = I.ordinary_identifiable_orders; wear = DELTA * I.capital_open
        unif = I.available_orders * fill
        acc("L01", "uniform_formation = available_orders x delivery_ratio", I.uniform_formation[m], unif[m])
        acc("L02", "ordinary_preallocation_delivered = identifiable ordinary orders x ratio", I.ordinary_preallocation_delivered[m], (ident * fill)[m])
        room = np.maximum(0, I.capacity - unif - I.allocation_protected_work)
        room_gdp = np.maximum(0, A.real_gdp_trn - unif - I.allocation_protected_work)
        donor = np.minimum(np.maximum(0, I.consumption_increment) * fill, room)
        acc("L03", "donor = min(max(0,consumption increment) x ratio, resource room [supply-based])", I.allocation_donor[m], donor[m])
        acc("L03b", "same with room based on realized real GDP", I.allocation_donor[m], np.minimum(np.maximum(0, I.consumption_increment) * fill, room_gdp)[m])
        tr = np.minimum(np.minimum(donor, np.maximum(0, ident - ident * fill)), np.maximum(0, wear - unif))
        acc("L04", "transfer = min(donor, ordinary unfilled order, wear shortfall)", I.allocation_transfer[m], tr[m])
        acc("L05", "formation = uniform formation + transfer", I.formation[m], (unif + I.allocation_transfer)[m])
        acc("L06", "Annual transfer = Investment transfer", A.allocation_transfer, I.allocation_transfer)
        acc("L07", "consumption debit = transfer", I.allocation_consumption_debit[m], I.allocation_transfer[m])
        acc("L08", "consumption_real = native proxy - transfer", A.consumption_real_trn, A.native_consumption_proxy_before_allocation - A.allocation_transfer)
        acc("L09", "investment_real = native proxy + transfer (consumption fall = investment rise)", A.investment_real_trn, A.native_investment_proxy_before_allocation + A.allocation_transfer)
        acc("L10", "consumption + investment unchanged by the switch", A.consumption_real_trn + A.investment_real_trn, A.native_consumption_proxy_before_allocation + A.native_investment_proxy_before_allocation)
        flag("L11", "donor, transfer >= 0; transfer <= donor", (I.allocation_donor[m] >= -1e-12) & (I.allocation_transfer[m] >= -1e-12) & (I.allocation_transfer[m] <= I.allocation_donor[m] + 1e-9))
        flag("L12", "transfer <= wear shortfall (replacement ceiling)", (I.allocation_transfer[m] <= np.maximum(0, wear - unif)[m] + 1e-9))
        flag("L13", "formation <= ordered (available) orders (ordered formation ceiling)", (I.formation[m] <= I.available_orders[m] + 1e-9))
        flag("L14", "transfer <= ordinary unfilled orders", (I.allocation_transfer[m] <= np.maximum(0, ident - ident * fill)[m] + 1e-9))
        flag("L15", "consumption stays non-negative", A.consumption_real_trn >= -1e-9)
        # allocation ledger
        acc("M01", "ledger consumption_debit = transfer", L.consumption_debit[m], I.allocation_transfer[m])
        acc("M02", "ledger mobilizable_before = donor", L.mobilizable_consumption_before[m], I.allocation_donor[m])
        acc("M03", "ledger mobilizable_after = donor - transfer", L.mobilizable_consumption_after[m], (I.allocation_donor - I.allocation_transfer)[m])
        acc("M04", "ordinary_delivered = pre-allocation ordinary delivery + transfer", L.ordinary_delivered[m], (I.ordinary_preallocation_delivered + I.allocation_transfer)[m])
        acc("M05", "replacement_delivered = min(formation, wear)", L.replacement_delivered[m], np.minimum(I.formation, wear)[m])
        acc("M06", "expansion_delivered = formation - replacement", L.expansion_delivered[m], (I.formation - np.minimum(I.formation, wear))[m])
        acc("M07", "policy_and_other delivered = formation - ordinary delivered", L.policy_and_other_delivered[m], (I.formation - L.ordinary_delivered)[m])
        acc("M08", "policy_and_other delivered = policy orders x delivery ratio (policy orders not displaced)", L.policy_and_other_delivered[m], (L.policy_and_other_orders * fill)[m])
        acc("M09", "unmet_ordinary = identifiable ordinary orders - ordinary delivered", L.unmet_ordinary[m], (ident - L.ordinary_delivered)[m])
        acc("M10", "resource_gdp = realized real GDP (output)", L.resource_gdp, A.real_gdp_trn)
        R_ = None
        try: R_ = pd.read_csv(f"{T}/Recovery/B113_reallocation__{p}__{r}.csv")
        except FileNotFoundError: pass
        if R_ is not None:
            acc("M12", "protected gross recovery = 1.2 x repair work (peacetime: 0); 1.2 is a ledger-observed constant ratio", L.protected_gross_recovery[m], (1.2 * R_.work_units)[m], 1e-6, 1e-9)
        else:
            flag("M12", "protected gross recovery = 1.2 x repair work (peacetime: 0); 1.2 is a ledger-observed constant ratio", L.protected_gross_recovery.abs() < 1e-12)
        flag("M11", "resource ceiling: formation + unspent donor + protected gross recovery <= resource (output)", (I.formation + I.allocation_donor - I.allocation_transfer + L.protected_gross_recovery)[m] <= L.resource_gdp[m] + 1e-9)
        # no double-add / one-time K reflection / uniform comparison
        tt = I.groupby("policy").allocation_transfer.apply(lambda s: s.gt(1e-12).idxmax() if s.gt(1e-12).any() else -1)
        for pol, idx in tt.items():
            ip = I[I.policy == pol].reset_index(drop=True); iu = IU[IU.policy == pol].reset_index(drop=True)
            ap = A[A.policy == pol].reset_index(drop=True); au = U[U.policy == pol].reset_index(drop=True)
            first = ip.allocation_transfer.gt(1e-12)
            if first.any():
                t = int(first.values.argmax())
                acc("N01", "up to the first transfer year: K_open identical to uniform method", ip.capital_open[:t + 1], iu.capital_open[:t + 1])
                acc("N02", "up to and including the first transfer year: desired demand identical to uniform (no double add)", ap.desired_real_trn[:t + 1], au.desired_real_trn[:t + 1], 1e-6, 1e-9)
                if t + 1 < len(ip):
                    acc("N03", "next-year K_open uplift vs uniform = this-year formation uplift (reflected once)", ip.capital_open[t + 1] - iu.capital_open[t + 1], ip.formation[t] - iu.formation[t], 1e-6, 1e-9)
                    acc("N04", "first-transfer-year formation uplift = transfer", ip.formation[t] - iu.formation[t], ip.allocation_transfer[t], 1e-6, 1e-9)
        info["n_rows"] += int(m.sum()); info["n_transfer"] += int((I.allocation_transfer[m] > 1e-12).sum())
        info["sumtr"] += float(I.allocation_transfer[m].sum())
        info["n_room_binds"] += int((room[m] < np.maximum(0, I.consumption_increment)[m] * fill[m] - 1e-12).sum())
        pos = tr[m] > 1e-12
        info["n_wear_binds"] += int((np.isclose(tr[m], np.maximum(0, wear - unif)[m]) & pos).sum())
        info["n_order_binds"] += int((np.isclose(tr[m], np.maximum(0, ident - ident * fill)[m]) & pos).sum())
        info["n_donor_binds"] += int((np.isclose(tr[m], donor[m]) & pos).sum())
        # uniform method has no allocation
        flag("U01", "uniform method: allocation transfer absent or zero", IU.get("allocation_transfer", pd.Series(0.0, index=IU.index)).fillna(0).abs() < 1e-12)
        acc("U02", "uniform method: K stock-flow and formation = available x ratio", IU.formation[IU.year > 2026], (IU.available_orders * IU.delivery_ratio)[IU.year > 2026])
for i, s in agg.items():
    rec(i, s["name"], "PASS" if s["ok"] else "FAIL", s["mx"], f"n={s['n']} bad={s['bad']}")
rec("L90", "transfer activity (INFO): rows with transfer>0, binding constraint counts, total", "INFO", None, str(info))
save(OUT, "Checks_B11_part2")
