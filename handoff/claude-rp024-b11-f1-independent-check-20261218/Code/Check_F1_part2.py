"""F1 part 2: independent checks of the F1 limited fix on the DELIVERED F1 ledgers against the fixed B11-4 (before) data.
No delivered Run/Compare/Analyze code is imported.  Usage: Check_F1_part2.py F_DIR T_B114 OUT"""
import sys, os, re, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
F, T, OUT = sys.argv[1:4]
ROUTE = "A_NEGATIVE_M05"; K0 = 2.8387741187228124 * 580; DELTA = 0.07790225103535901; CAP = 0.2576219467189541
M2 = ("B113_uniform", "B113_reallocation"); R4 = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"); EV = {"TAIWAN": 2028, "NANKAI": 2032, "COMPOUND": 2032}
NAA = {m: pd.read_csv(f"{F}/Native_Annual_{m}.csv") for m in M2}
def after(m, r):
    n = NAA[m]; n = n[n.risk_case == r].sort_values("year").reset_index(drop=True)
    I = pd.read_csv(f"{F}/Investment/{m}__{ROUTE}__{r}.csv").sort_values("year").reset_index(drop=True)
    Fi = pd.read_csv(f"{F}/Fiscal/{m}__{ROUTE}__{r}.csv"); lp = f"{F}/Allocation/{m}__{ROUTE}__{r}.csv"; L = pd.read_csv(lp).sort_values("year").reset_index(drop=True) if os.path.exists(lp) else None
    rp = f"{F}/Recovery/{m}__{ROUTE}__{r}.csv"; R = pd.read_csv(rp).sort_values("year").reset_index(drop=True) if os.path.exists(rp) else None
    return n, I, Fi, L, R
def before(m, r):
    sel = lambda d: d[d.policy == "N3"].sort_values("year").reset_index(drop=True)
    A = sel(pd.read_csv(f"{T}/Annual/{ROUTE}__{m}__{r}.csv")); I = sel(pd.read_csv(f"{T}/Investment/{m}__{ROUTE}__{r}.csv"))
    return A, I, pd.read_csv(f"{T}/Investment/{m}__{ROUTE}__{r}.csv"), pd.read_csv(f"{T}/Annual/{ROUTE}__{m}__{r}.csv")
agg = {}
def acc(i, name, a, b, atol=TOL_ABS, rtol=TOL_REL):
    ok, mx, n = close(a, b, atol, rtol); s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0)); s["ok"] &= ok; s["mx"] = max(s["mx"], mx); s["n"] += n
def flag(i, name, cond):
    s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0)); c = np.asarray(cond, bool).ravel(); s["n"] += c.size; s["ok"] &= bool(c.all())
rows_legacy = []; rows_sum = []; rows_ann = []; rows_f2 = []; rows_f3 = []
AF = {}
for m in M2:
    for r in R4:
        n, I, Fi, L, R = after(m, r); bA, bI, bIall, bAall = before(m, r)
        AF[(m, r)] = (n, I, Fi, L, R)
        sq = bIall[bIall.policy == "SQ"].sort_values("year").reset_index(drop=True)
        # ---------- F1 ----------
        d_after = (I.legacy_demand_core - sq.legacy_demand_core).abs(); d_before = (bI.legacy_demand_core - sq.legacy_demand_core).abs()
        acc("F1a", "after fix: N3 legacy demand core == fixed same-year SQ legacy core (same mode/risk), all 240 rows", I.legacy_demand_core, sq.legacy_demand_core, 1e-12, 0)
        contaminated = (d_before > 1e-9).values
        rows_legacy.append(dict(mode=m, risk=r, n_years=30, contaminated_before=int(contaminated.sum()), max_after_minus_SQ=float(d_after.max()), first_year=int(I.year[contaminated].min()) if contaminated.any() else None, last_year=int(I.year[contaminated].max()) if contaminated.any() else None,
                                max_before_minus_SQ=float(d_before.max())))
        flag("F1b", "years where before==SQ are unchanged by the fix (no collateral change to the legacy core)", (I.legacy_demand_core - bI.legacy_demand_core).abs()[~contaminated] < 1e-12)
        flag("F1c", "every contaminated year moved (the fix acts exactly where the contamination was)", (I.legacy_demand_core - bI.legacy_demand_core).abs()[contaminated] > 1e-9)
        # mechanism of the old contamination: legacy_before = SQ legacy x b6_factor^0.65 (own previous-year unmet-demand share)
        D = bI.desired; Yb = bA.real_gdp_trn; lag = ((D - Yb).clip(lower=0) / D.clip(lower=1e-12)).shift(1).fillna(0); b6 = 1 - np.minimum(.01, .10 * lag)
        acc("F1d", "mechanism: contaminated legacy core (before) = SQ legacy x B6^0.65, B6 = 1 - min(1%, 10% x previous-year unmet share) [labor correction applied twice]", bI.legacy_demand_core, sq.legacy_demand_core * b6 ** 0.65, 1e-9, 1e-9)
        # ---------- supply side keeps the labor correction ----------
        acc("L1", "capacity_labor_factor = labor_index^0.65 (after)", I.capacity_labor_factor, I.labor_index ** 0.65)
        Ka = I.capital_open - I.damage
        sup = 580 * I.technology * I.disruption * (Ka / K0) ** 0.35 * I.labor_index ** 0.65
        acc("L2", "supply capacity = 580 x tech x disruption x ((K_open-damage)/K0)^0.35 x labor_index^0.65 (after; labor correction on the SUPPLY side)", I.capacity, sup)
        flag("L3", "supply-side labor factor is NOT replaced by legacy core: capacity differs from legacy_demand_core in 2028-55 (capacity is supply, legacy is demand; 2027 equal because no labor correction yet)", (I.capacity - I.legacy_demand_core).abs()[2:] > 1e-9)
        # labor_index = native workforce index x B6 factor x skill factor ; B6 from own previous-year unmet-demand share
        Y = n.real_gdp_trn; Da = n.desired_real_trn; lag_a = ((Da - Y).clip(lower=0) / Da.clip(lower=1e-12)).shift(1).fillna(0); b6a = 1 - np.minimum(.01, .10 * lag_a)
        sk = n.b5_b10_skill_factor
        nat = I.labor_index / (b6a * sk)
        rows_f3.append(dict(mode=m, risk=r, native_index_2027=float(nat[1]), native_index_2055=float(nat[29]), b6_min=float(b6a.min()), skill_min=float(sk.min()), labor_index_2055=float(I.labor_index[29])))
        w = I.prevailing_weakness
        acc("F3a", "skill factor = 1 - min(0.10 x weakness, 0.5%)  [F3: skill component]", sk, 1 - np.minimum(.10 * w, .005))
        flag("F3b", "B6 labor factor = 1 - min(1%, 10% x previous-year unmet share) lies in [0.99, 1]  [F3: previous-year unmet-demand component]", (b6a >= 0.99 - 1e-12) & (b6a <= 1 + 1e-12))
        # ---------- F2 ----------
        pg = Y.shift(1)
        acc("F2a", "ordinary_finance = CAP x previous real GDP (GDP-linked ordinary frame)", I.ordinary_finance[1:], (CAP * pg)[1:])
        acc("F2b", "before-price funding cap = min(ordinary_finance, preceding operating-surplus proxy)", I.before_price_funding_cap[1:], np.minimum(I.ordinary_finance, I.preceding_operating_proxy)[1:])
        acc("F2c", "wanted = ordinary_finance x (0.9 - min(2 x weakness, .35) + min(2 x expansion, .10))  [desired]", I.ordinary_wanted[1:], (I.ordinary_finance * (0.9 - np.minimum(2 * w, .35) + np.minimum(2 * I.prevailing_expansion, .10)))[1:])
        acc("F2d", "authorized = min(wanted, funding cap)  [decision]", I.ordinary_authorized[1:], np.minimum(I.ordinary_wanted, I.ordinary_funding_cap)[1:])
        env = 0.15 * pg
        acc("F2e", "demand_shift = authorized - 0.15 x previous GDP (old envelope subtraction kept)", I.demand_shift[1:], (I.ordinary_authorized - env)[1:])
        bind = (I.before_price_funding_cap[1:] < I.ordinary_finance[1:] - 1e-9).sum()
        rows_f2.append(dict(mode=m, risk=r, years_operating_proxy_binds=int(bind), min_cap_over_finance=float((I.before_price_funding_cap / I.ordinary_finance)[1:].min()), n_years_cap_lt_envelope=int((I.before_price_funding_cap[1:] < env[1:] - 1e-9).sum())))
        # ---------- accounting identities after the fix ----------
        acc("I1", "K_close = K_open + formation - depreciation + repair - damage", I.capital_close, I.capital_open + I.formation - I.depreciation + I.repair - I.damage)
        acc("I2", "depreciation = DELTA x K_open (2027-55; 2026 is the zero-flow anchor)", I.depreciation[1:], (DELTA * I.capital_open)[1:])
        acc("I3", "K_open(t+1) = K_close(t)", I.capital_open[1:].values, I.capital_close[:-1].values)
        acc("I4", "real GDP = min(desired, supply)", n.real_gdp_trn, np.minimum(n.desired_real_trn, n.supply_potential_real_trn))
        acc("I5", "supply potential (annual) = capacity (investment ledger)", n.supply_potential_real_trn, I.capacity)
        acc("I6", "nominal GDP = real GDP x implicit deflator", n.nominal_gdp_trn, n.real_gdp_trn * n.implicit_gdp_deflator, 1e-6, 1e-9)
        flag("I7", "2026 anchor: real 580, nominal 600", (abs(n.real_gdp_trn[0] - 580) < 1e-9) & (abs(n.nominal_gdp_trn[0] - 600) < 1e-9))
        flag("I8", "all 30 years converged", n.resolution_converged.astype(str).str.lower().isin(["true", "1"]) & (n.convergence_work_residual.abs().fillna(0) < 1e-9))
        flag("I9", "years 2026-55 (30 rows, no gaps)", (n.year.values == np.arange(2026, 2056)))
        # allocation rule (reallocation) and uniform formation
        fill = I.delivery_ratio
        acc("A1", "uniform formation = available_orders x delivery_ratio", I.uniform_formation[1:], (I.available_orders * fill)[1:])
        if m == "B113_reallocation":
            wear = DELTA * I.capital_open; unif = I.available_orders * fill; ident = I.ordinary_identifiable_orders
            room = np.maximum(0, I.capacity - unif - I.allocation_protected_work); donor = np.minimum(np.maximum(0, I.consumption_increment) * fill, room)
            acc("A2", "donor = min(max(0, consumption increment) x ratio, resource room)", I.allocation_donor[1:], donor[1:])
            tr = np.minimum(np.minimum(donor, np.maximum(0, ident - ident * fill)), np.maximum(0, wear - unif))
            acc("A3", "transfer = min(donor, ordinary unfilled orders, wear shortfall)", I.allocation_transfer[1:], tr[1:])
            acc("A4", "formation = uniform + transfer", I.formation[1:], (unif + I.allocation_transfer)[1:])
            flag("A5", "transfer >= 0, <= donor", (I.allocation_transfer >= -1e-12) & (I.allocation_transfer <= I.allocation_donor + 1e-9))
            acc("A6", "Allocation ledger consumption_debit = transfer", L.consumption_debit[1:], I.allocation_transfer[1:])
        else:
            acc("A2u", "uniform: formation = uniform formation, no transfer", I.formation, I.uniform_formation)
        # recovery ledger
        if R is not None:
            work = R.work_units; rep = R.repairs_real_trn
            acc("R1", "repairs = 0.85 x work units", rep, 0.85 * work)
            acc("R2", "backlog_close = backlog_open + damage - repairs", R.backlog_real_trn, R.backlog_open_real_trn + R.damage_tw_real_trn + R.damage_na_real_trn - rep)
            acc("R3", "backlog_open(t+1) = backlog_close(t)", R.backlog_open_real_trn[1:].values, R.backlog_real_trn[:-1].values)
            acc("R4", "Investment repair = Recovery repairs", I.repair, rep)
        # fiscal debt accounting
        for sc, g in Fi.groupby("scope"):
            g = g.sort_values("year")
            acc("G1", "debt_close = debt_open + net_issuance - net_redemption (each scope)", g.debt_close, g.debt_open + g.net_issuance - g.net_redemption, 1e-6, 1e-9)
            acc("G2", "debt_open(t+1) = debt_close(t) (each scope)", g.debt_open[1:].values, g.debt_close[:-1].values, 1e-6, 1e-9)
        gg = Fi[Fi.scope == "GENERAL_GOVERNMENT"].sort_values("year"); parts = Fi[Fi.scope != "GENERAL_GOVERNMENT"].groupby("year").pb.sum()
        acc("G3", "general-government PB = sum of the three scopes", gg.pb.values, parts.values, 1e-6, 1e-9)
        # ---------- exogenous / unchanged-by-construction inputs vs dynamic response ----------
        for c in ("technology", "disruption", "damage"):
            acc("U-" + c, f"{c}: identical before/after (exogenous input; not changed by F1)", I[c], bI[c], 1e-12, 0)
        flag("U-pol_vat", "N3 policy VAT rate/basket index (B1 policy input) identical before/after", (n.policy_vat_standard_rate.values == pd.read_csv(f"{T}/Annual/{ROUTE}__{m}__{r}.csv").pipe(lambda d: d[d.policy == "N3"]).sort_values("year").pipe(lambda d: d.get("policy_vat_standard_rate", n.policy_vat_standard_rate)).values) if "policy_vat_standard_rate" in pd.read_csv(f"{T}/Annual/{ROUTE}__{m}__{r}.csv").columns else np.ones(30, bool))
        # ---------- before/after aggregates (independent re-aggregation) ----------
        if m == "B113_reallocation": cons_a = n.consumption_real_trn - I.allocation_transfer; inv_a = n.investment_real_trn + I.allocation_transfer
        else: cons_a = n.consumption_real_trn; inv_a = n.investment_real_trn
        hh_a = n.household_resource_nominal_trn / n.implicit_gdp_deflator
        G = lambda d, c: d[c].values
        METR = dict(real_gdp=(n.real_gdp_trn.values, bA.real_gdp_trn.values), consumption=(cons_a.values, bA.consumption_real_trn.values), investment=(inv_a.values, bA.investment_real_trn.values),
                    formation=(I.formation.values, bI.formation.values), capital_close=(I.capital_close.values, bI.capital_close.values), labor_index=(I.labor_index.values, bI.labor_index.values),
                    gg_pb=(n.gg_pb.values, bA.gg_pb.values), central_uncovered=(n.central_uncovered_need.values, bA.central_uncovered_need.values), backlog=(n.backlog_real_trn.values, bA.backlog_real_trn.values),
                    work_units=(n.work_units.values, bA.work_units.values), household=(hh_a.values, bA.household_real_resources.values), nominal_gdp=(n.nominal_gdp_trn.values, bA.nominal_gdp_trn.values))
        for k, (a_, b_) in METR.items():
            dd = a_ - b_; j = int(np.abs(dd).argmax()); rows_ann.append(dict(mode=m, risk=r, metric=k, max_abs_diff=float(abs(dd[j])), year=2026 + j, before=float(b_[j]), after=float(a_[j]), diff=float(dd[j])))
        rows_sum.append(dict(mode=m, risk=r, gdp2055_before=float(bA.real_gdp_trn[29]), gdp2055_after=float(n.real_gdp_trn[29]), cum_gdp_delta=float((n.real_gdp_trn - bA.real_gdp_trn).sum()),
                             backlog2055_delta=float(n.backlog_real_trn[29] - bA.backlog_real_trn[29]), uncovered2055_delta=float(n.central_uncovered_need[29] - bA.central_uncovered_need[29]),
                             _after=dict(gdp=n.real_gdp_trn.values, hh=hh_a.values, unc=n.central_uncovered_need.values, pb=n.gg_pb.values, nom=n.nominal_gdp_trn.values, back=n.backlog_real_trn.values),
                             _before=dict(gdp=bA.real_gdp_trn.values, hh=bA.household_real_resources.values, unc=bA.central_uncovered_need.values, pb=bA.gg_pb.values, nom=bA.nominal_gdp_trn.values, back=bA.backlog_real_trn.values)))
# ---- publish aggregated checks
for i, s in agg.items(): rec(i, s["name"], "PASS" if s["ok"] else "FAIL", s["mx"], f"n={s['n']}")
L1 = pd.DataFrame(rows_legacy); L1.to_csv(f"{OUT}/F1_Legacy_Core_Check_F1.csv", index=False)
rec("F1e", "contaminated years before the fix (sum over 8 series)", "PASS" if L1.contaminated_before.sum() == 86 else "FAIL", None, f"{int(L1.contaminated_before.sum())} (reported 86); per series {L1.contaminated_before.tolist()}")
rec("F1f", "max |N3 legacy core - SQ legacy core| before the fix", "INFO", float(L1.max_before_minus_SQ.max()), "before fix: up to this many trn real")
pd.DataFrame(rows_f2).to_csv(f"{OUT}/F2_Funding_Relations_F1.csv", index=False); pd.DataFrame(rows_f3).to_csv(f"{OUT}/F3_Labor_Skill_Relations_F1.csv", index=False)
F2 = pd.DataFrame(rows_f2)
rec("F2f", "F2 finding re-explained (INFO): in A/N3 demand-bound late years the cap binds through the operating-surplus proxy (min rule), not through a changed ordinary frame; after F1 the min rule and 0.15 x previous-GDP envelope subtraction are unchanged", "INFO", None, f"series with proxy binding: {int((F2.years_operating_proxy_binds>0).sum())}/8; years total {int(F2.years_operating_proxy_binds.sum())}; min cap/finance {F2.min_cap_over_finance.min():.4f}")
# ---- recovery years (B9 definition), before/after, and own-peacetime gaps
def recov(after_, before_, risk, bg):
    pass
SUM = pd.DataFrame([{k: v for k, v in x.items() if not k.startswith("_")} for x in rows_sum])
def years(gdp, hh, unc, pb, nom, back, bg, risk):
    if risk not in EV: return dict(physical="N/A", gdp="N/A", household="N/A", fiscal="N/A")
    idx = [i for i in range(30) if 2026 + i >= EV[risk]]
    def streak(pred):
        for k in range(len(idx) - 2):
            if all(pred(i) for i in idx[k:k + 3]): return 2026 + idx[k]
        return "not_reached"
    ph = next((2026 + i for i in idx if back[i] < 1e-9), "not_reached")
    return dict(physical=ph, gdp=streak(lambda i: gdp[i] >= .99 * bg["gdp"][i]), household=streak(lambda i: hh[i] >= .99 * bg["hh"][i]),
                fiscal=streak(lambda i: unc[i] <= bg["unc"][i] + 0.01 and (pb[i] - bg["pb"][i]) >= -0.01 * bg["nom"][i]))
res = []
for x in rows_sum:
    m, r = x["mode"], x["risk"]; bgx = [y for y in rows_sum if y["mode"] == m and y["risk"] == "BACKGROUND"][0]
    ra = years(**x["_after"], bg=bgx["_after"], risk=r); rb = years(**x["_before"], bg=bgx["_before"], risk=r)
    gap_a = float((x["_after"]["gdp"] - bgx["_after"]["gdp"]).sum()); gap_b = float((x["_before"]["gdp"] - bgx["_before"]["gdp"]).sum())
    res.append(dict(mode=m, risk=r, cum_gdp_own_gap_before=gap_b, cum_gdp_own_gap_after=gap_a, own_gap_change=gap_a - gap_b, **{f"{k}_before": v for k, v in rb.items()}, **{f"{k}_after": v for k, v in ra.items()}))
REC = pd.DataFrame(res); SUM = SUM.merge(REC, on=["mode", "risk"]); SUM.to_csv(f"{OUT}/Before_After_Summary_Recomputed_F1.csv", index=False); pd.DataFrame(rows_ann).to_csv(f"{OUT}/Before_After_Annual_MaxDiff_F1.csv", index=False)
# compare with the delivered Summary.csv (delivered numbers) - re-aggregation parity
S = pd.read_csv(f"{F}/Summary.csv").set_index(["mode", "risk"]); Z = SUM.set_index(["mode", "risk"])
acc2 = lambda i, nm, a, b, atol=1e-9: chk(i, nm, a, b, atol, 0)
acc2("S1", "2055 real GDP before/after and delta equal delivered Summary.csv (8 series)", Z.gdp2055_after.values - Z.gdp2055_before.values, S.loc[Z.index, "real_gdp_trn_delta_2055"].values)
acc2("S2", "cumulative GDP delta equals delivered Summary.csv", Z.cum_gdp_delta.values, S.loc[Z.index, "cumulative_gdp_delta"].values)
acc2("S3", "cumulative own-peacetime gap before/after equal delivered Summary.csv", np.r_[Z.cum_gdp_own_gap_before.values, Z.cum_gdp_own_gap_after.values], np.r_[S.loc[Z.index, "cumulative_gdp_own_gap_before"].values, S.loc[Z.index, "cumulative_gdp_own_gap_after"].values])
acc2("S4", "2055 backlog and central-uncovered deltas equal delivered Summary.csv", np.r_[Z.backlog2055_delta.values, Z.uncovered2055_delta.values], np.r_[S.loc[Z.index, "backlog_real_trn_delta_2055"].values, S.loc[Z.index, "central_uncovered_need_delta_2055"].values], 1e-9)
cm = {"physical": "physical_recovery", "gdp": "gdp_recovery", "household": "household_recovery", "fiscal": "fiscal_recovery"}
def norm(v): return str(v).replace("N/A", "").replace("nan", "").replace("None", "") if not isinstance(v, (int, np.integer)) else str(int(v))
badr = []
for idx, row in Z.iterrows():
    for k, c in cm.items():
        for tag in ("before", "after"):
            mine = row[f"{k}_{tag}"]; theirs = S.loc[idx, f"{c}_{tag}"]
            ok = (str(int(mine)) == str(int(theirs))) if isinstance(mine, (int, np.integer)) and pd.notna(theirs) and str(theirs).replace(".0", "").isdigit() else (not isinstance(mine, (int, np.integer)) and (pd.isna(theirs) or str(theirs) in ("", "nan")))
            if not ok and str(mine) == "not_reached" and (pd.isna(theirs) or str(theirs) in ("", "nan")): ok = True
            if not ok: badr.append((idx, k, tag, mine, theirs))
rec("S5", "recovery years (physical/GDP/household/fiscal) before and after, independent B9-definition re-judgement, equal delivered Summary.csv", "PASS" if not badr else "FAIL", None, f"mismatches={badr[:4]}")
rec("S6", "recovery judgements unchanged by the fix in all 6 crisis series (4 columns, before = after)", "PASS" if all(str(row[f'{k}_before']) == str(row[f'{k}_after']) for _, row in Z.iterrows() for k in cm) else "FAIL", None, "")
rng = lambda s: f"{s.min():.3f}..{s.max():.3f}"
rec("S7", "2055 real GDP increase over the 8 series (report: 0.007..0.065 at 3 decimals)", "PASS" if round((Z.gdp2055_after - Z.gdp2055_before).min(), 3) == 0.007 and round((Z.gdp2055_after - Z.gdp2055_before).max(), 3) == 0.065 else "FAIL", None, rng(Z.gdp2055_after - Z.gdp2055_before))
pc = Z.loc[(slice(None), "BACKGROUND"), "cum_gdp_delta"]; cc = Z.loc[(slice(None), ["TAIWAN", "NANKAI", "COMPOUND"]), "own_gap_change"]
rec("S8", "peacetime cumulative GDP increase 0.292..0.357; crisis cumulative decline of crisis-minus-peacetime gap 1.184..2.831 (reported figures; own-gap change per crisis series shown)", "INFO", None, f"peacetime cum delta {rng(pc)}; crisis cum delta {rng(Z.loc[(slice(None), ['TAIWAN','NANKAI','COMPOUND']), 'cum_gdp_delta'])}; own-gap change {rng(cc)}")
rec("S9", "unchanged in all 8 series: 2055 backlog and 2055 central-uncovered (|delta| max)", "PASS" if max(Z.backlog2055_delta.abs().max(), Z.uncovered2055_delta.abs().max()) < 1e-9 else "FAIL", float(max(Z.backlog2055_delta.abs().max(), Z.uncovered2055_delta.abs().max())), "")
# Report 'annual propagation' table parity
rep = open(f"{F}/Report.md").read(); AN = pd.DataFrame(rows_ann); nm = {"GDP（実質兆円）": "real_gdp", "消費（実質兆円）": "consumption", "投資（実質兆円）": "investment", "実現形成（実質兆円）": "formation", "期末資本（実質兆円）": "capital_close", "労働指数": "labor_index", "GG基礎的財政収支（名目兆円）": "gg_pb", "中央未充当（名目兆円）": "central_uncovered", "期末残工事（実質兆円）": "backlog", "施工量（作業単位）": "work_units"}
bad = []
for line in rep.splitlines():
    mm = re.match(r"\| (.+?) \| (一律納入|更新優先)・(.+?)・(\d{4}) \| ([-\d.]+) \| ([-\d.]+) \| ([-\d.]+) \|", line)
    if mm and mm.group(1) in nm:
        k = nm[mm.group(1)]; sub = AN[AN.metric == k]; best = sub.iloc[sub.max_abs_diff.argmax()]
        want_mode = "B113_uniform" if mm.group(2) == "一律納入" else "B113_reallocation"
        rk = {"平時": "BACKGROUND", "台湾": "TAIWAN", "南海": "NANKAI", "複合": "COMPOUND"}[mm.group(3)]
        okk = best["mode"] == want_mode and best.risk == rk and best.year == int(mm.group(4)) and abs(best["diff"] - float(mm.group(7))) < 1e-5 and abs(best.before - float(mm.group(5))) < 1e-5
        if not okk: bad.append((mm.group(1), (best["mode"], best.risk, int(best.year), round(best["diff"], 6)), mm.group(0)[:60]))
rec("S10", "Report 'annual propagation' table (10 metrics: location of the max abs difference, before, delta) reproduced from my own before/after data", "PASS" if not bad else "FAIL", None, f"mismatches={bad[:3]}")

# Report tables (before/after, 8 rows) vs my own recomputation
bad1 = []; n1 = 0; bad2 = []; n2 = 0
mn = {"一律納入": "B113_uniform", "更新優先": "B113_reallocation"}; rk = {"平時": "BACKGROUND", "台湾": "TAIWAN", "南海": "NANKAI", "複合": "COMPOUND"}
for line in rep.splitlines():
    m1 = re.match(r"\| (一律納入|更新優先) \| (平時|台湾|南海|複合) \| ([\d.]+)→([\d.]+) \| ([-+\d.]+) \| ([-+\d.]+) \| ([-+\d.]+) \| ([-+\d.]+) \|", line)
    if m1:
        z = Z.loc[(mn[m1.group(1)], rk[m1.group(2)])]; n1 += 1
        vals = [(z.gdp2055_before, m1.group(3)), (z.gdp2055_after, m1.group(4)), (z.cum_gdp_delta, m1.group(5)), (z.own_gap_change, m1.group(6)), (z.backlog2055_delta, m1.group(7)), (z.uncovered2055_delta, m1.group(8))]
        for mine, txt in vals:
            dec = len(txt.split(".")[1]) if "." in txt else 0
            if abs(round(float(mine), dec) - float(txt)) > 1.01 * 10 ** (-dec) / 2 + 1e-12: bad1.append((m1.group(1), m1.group(2), txt, round(float(mine), dec)))
    m2 = re.match(r"\| (一律納入|更新優先) \| (台湾|南海|複合) \| (\S+)→(\S+) \| (\S+)→(\S+) \| (\S+)→(\S+) \| (\S+)→(\S+) \|", line)
    if m2:
        z = Z.loc[(mn[m2.group(1)], rk[m2.group(2)])]; n2 += 1
        for k, (tb, ta) in zip(("physical", "gdp", "household", "fiscal"), [(m2.group(3), m2.group(4)), (m2.group(5), m2.group(6)), (m2.group(7), m2.group(8)), (m2.group(9), m2.group(10))]):
            cv = lambda v: "未達" if str(v) == "not_reached" else str(v)
            if cv(z[f"{k}_before"]) != tb or cv(z[f"{k}_after"]) != ta: bad2.append((m2.group(1), m2.group(2), k, tb, ta, cv(z[f"{k}_before"]), cv(z[f"{k}_after"])))
rec("S11", "Report before/after table (8 rows x 6 values: 2055 GDP before/after, cumulative delta, crisis-minus-own-peacetime change, 2055 backlog/uncovered delta) equals my rounding of my own numbers", "PASS" if n1 == 8 and not bad1 else "FAIL", None, f"rows={n1} mismatches={bad1[:3]}")
rec("S12", "Report recovery table (6 crisis series x 4 recovery years, before->after) equals my independent re-judgement", "PASS" if n2 == 6 and not bad2 else "FAIL", None, f"rows={n2} mismatches={bad2[:3]}")
save(OUT, "Checks_F1_part2")
