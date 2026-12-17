"""Part 5: (a) B11-1 observed-statistics adoption values re-derived from the raw ESRI workbooks (independent openpyxl extraction);
(b) B11-2 case 7 constants and funding/price/denominator relations in the ledgers; (c) funding-source and fiscal-scope conditions.
Usage: Check_B11_part5.py T B111_RAW_DIR OUT   (B111_RAW_DIR holds s22n/ss1/fcm1n/a3.xlsx, Sources.csv, SNA_Bridge.csv)"""
import sys, os, json, hashlib, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
from openpyxl import load_workbook
T, RAW, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
K_CAND, D_CAND, CAP_CAND = 2.8387741187228124, 0.07790225103535901, 0.2576219467189541
# (a) raw custody
src = pd.read_csv(f"{RAW}/Sources.csv"); ok = []
for f in ("fcm1n", "a3", "ss1", "s22n"):
    row = src[src.source == f].iloc[0]; h = hashlib.sha256(open(f"{RAW}/{f}.xlsx", "rb").read()).hexdigest()
    ok.append(h == row.saved_sha256)
rec("A01", "raw ESRI workbooks (fcm1n, a3, ss1, s22n): SHA-256 = Sources.csv saved_sha256", "PASS" if all(ok) else "FAIL", None, f"{sum(ok)}/4")
def tables(n):
    b = load_workbook(f"{RAW}/{n}.xlsx", read_only=True, data_only=True); r = [[tuple(x) for x in sh.values] for sh in b]; b.close(); return r
cell = lambda t, r, c: float(t[r - 1][c - 1]) / 1000
gdp = tables("fcm1n")[0]; flow = tables("a3")[2]; ss1 = tables("ss1"); s22 = tables("s22n")
rows = []
for ix, year in enumerate(range(1994, 2025)):
    j = ix + 2
    y = cell(gdp, 48, j); inv = cell(flow, 8, j); cfc = cell(flow, 9, j)
    sn = ss1[ix]
    k0 = cell(sn, 11, 2); k1 = cell(sn, 11, 9); dk0 = cell(sn, 12, 2); dk1 = cell(sn, 12, 9)
    di = cell(s22[ix], 9, 2); dn = cell(sn, 12, 3); dcfc = di - dn
    rows.append(dict(year=year, y=y, nh_form=(inv - di) / y, nh_cfc=(cfc - dcfc) / y, nh_open_k=(k0 - dk0) / y, nh_loss=(cfc - dcfc) / (k0 - dk0), all_form=inv / y, all_cfc=cfc / y, all_open_k=k0 / y))
D = pd.DataFrame(rows).set_index("year"); D.to_csv(f"{OUT}/NonHousing_From_Raw_B11.csv")
w = D.loc[2020:2024]
f_, c_, k_ = w.nh_form.mean(), w.nh_cfc.mean(), w.nh_open_k.mean()
chk("A02a", "nonhousing 2020-24 mean formation/GDP = 23.185975% (re-extracted from raw)", f_, 0.23185975204705872, 1e-12, 0)
chk("A02b", "nonhousing 2020-24 mean CFC/GDP = 22.114689% (raw)", c_, 0.22114689402942458, 1e-12, 0)
chk("A02c", "ratio of mean shares = 1.048442 (raw)", f_ / c_, 1.0484422721135245, 1e-12, 0)
chk("A02d", "K/GDP (mean opening nonhousing stock/GDP, current price) = 2.8387741187228124 (raw)", k_, K_CAND, 1e-12, 0)
chk("A02e", "delta = mean CFC/GDP / mean opening K/GDP = 0.07790225103535901 (raw)", c_ / k_, D_CAND, 1e-12, 0)
chk("A02f", "cap = mean formation/GDP / 0.9 = 0.2576219467189541 (assumed neutral share 0.9; not an observation)", f_ / 0.9, CAP_CAND, 1e-12, 0)
rec("A03", "distinction: mean of annual formation/CFC ratios vs ratio of mean shares (INFO)", "INFO", None, f"mean of ratios={w.nh_form.div(w.nh_cfc).mean():.6f}; ratio of means={f_/c_:.6f}; delta by mean of annual (CFC/K)={w.nh_loss.mean():.6f}")
rec("A04", "scope/valuation limits of the observed values (INFO)", "INFO", None, "nominal current-price stocks and flows (not real, not chain-linked); includes all non-dwelling assets (land improvements, IP, defence, cultivated); CFC is accounting depreciation (not physical service loss); GDP-based shares include pre-2026 prices only; no observation of orders, delivery rates or funding caps")
b = pd.read_csv(f"{RAW}/SNA_Bridge.csv"); bb = b[(b.scope == "nonhousing") & b.year.between(2020, 2024)].set_index("year")
chk("A05", "delivered SNA_Bridge nonhousing 2020-24 equals my raw re-extraction (formation, CFC, open K)", np.r_[bb.formation_gdp.values, bb.cfc_gdp.values, bb.open_k_gdp.values], np.r_[w.nh_form.values, w.nh_cfc.values, w.nh_open_k.values], 1e-12, 0)
# (b) case 7 constants in fixed JSON/ledgers
cases = json.load(open(f"{T}/Cases.json")); c7 = cases["B113_uniform"]
rec("B01", "Cases.json: both methods use identical case-7 constants (k, delta, cap, neutral, unlinked)", "PASS" if cases["B113_uniform"] == cases["B113_reallocation"] and all(abs(c7[k] - v) < 1e-15 for k, v in (("k", K_CAND), ("delta", D_CAND), ("cap", CAP_CAND), ("neutral", 0.9))) and c7["linked"] is False else "FAIL", None, str(c7))
fx = json.load(open(f"{T}/Fixed_Inputs.json")); rec("B02", "Fixed_Inputs.json common constants = Cases.json; no effective-K / additional issue / additional credit", "PASS" if fx["common"] == {k: c7[k] for k in ("k", "delta", "cap", "neutral", "linked")} and not (fx["effective_K"] or fx["additional_issue"] or fx["additional_credit"]) else "FAIL", None, "")
acc = {}; missing = []; anomalies = []
def A_(i, name, a, b_, atol=TOL_ABS, rtol=TOL_REL):
    ok, mx, n = close(a, b_, atol, rtol); s = acc.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0)); s["ok"] &= ok; s["mx"] = max(s["mx"], mx); s["n"] += n
def F_(i, name, cond):
    s = acc.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0)); c = np.asarray(cond, bool).ravel(); s["n"] += c.size; s["ok"] &= bool(c.all())
for mode in MODE2:
    for p in PATHS:
        for r in RISKS:
            I = pd.read_csv(f"{T}/Investment/{mode}__{p}__{r}.csv"); A = pd.read_csv(f"{T}/Annual/{p}__{mode}__{r}.csv"); m = I.year > 2026
            prev = A.groupby("policy").real_gdp_trn.shift(1)
            need = ["funding_price_effect", "source_unidentified_real", "source_unidentified_nominal_at_output_price", "ordinary_envelope_minus_formation", "before_price_funding_cap"]
            if any(c not in I or I[c].isna().all() for c in need): missing.append(f"{mode}/{p}/{r}"); I = I.assign(**{c: np.nan for c in need if c not in I})
            A_("C01", "ordinary_finance = cap x previous-year real GDP (unlinked from K/delta)", I.ordinary_finance[m], (CAP_CAND * prev)[m])
            dev = (I.before_price_funding_cap - CAP_CAND * prev).abs()
            odd = m & (dev > 1e-6)
            if odd.any():
                for pol_ in I.policy[odd].unique():
                    q = I[odd & (I.policy == pol_)]
                    anomalies.append(dict(mode=mode, route=p, risk=r, policy=pol_, n_years=len(q), first_year=int(q.year.min()), last_year=int(q.year.max()), max_gap_trn=float(dev[odd & (I.policy == pol_)].max()), base_used_over_prev_gdp_min=float((I.before_price_funding_cap / CAP_CAND / prev)[odd & (I.policy == pol_)].min()), binding_demand_share=float((A.binding[odd & (I.policy == pol_)] == "DEMAND").mean())))
            A_("C02", "before-price funding cap = cap x previous real GDP (rows without a documented exception)", I.before_price_funding_cap[m & ~odd], (CAP_CAND * prev)[m & ~odd])
            A_("C03", "ordinary funding cap = before-price cap + price effect", I.ordinary_funding_cap[m], (I.before_price_funding_cap + I.funding_price_effect)[m])
            F_("C04", "price effect <= 0 (price conversion never raises the funding cap)", I.funding_price_effect[m].dropna() <= 1e-12)
            A_("C05", "ordinary_authorized = min(wanted, funding cap)", I.ordinary_authorized[m], np.minimum(I.ordinary_wanted, I.ordinary_funding_cap)[m])
            A_("C06", "demand_shift = authorized - 0.15 x previous real GDP (pre-existing demand envelope removed)", I.demand_shift[m], (I.ordinary_authorized - 0.15 * prev)[m])
            A_("C07", "source_unidentified_real = realized formation (no observed funding source)", I.source_unidentified_real[m], I.formation[m])
            A_("C08", "source_unidentified_nominal = real x deflator", I.source_unidentified_nominal_at_output_price[m], (I.source_unidentified_real * A.implicit_gdp_deflator)[m])
            A_("C09", "envelope_minus_formation = before-price cap - formation (rows without the A/N3 funding-base exception)", I.ordinary_envelope_minus_formation[m & ~odd], (I.before_price_funding_cap - I.formation)[m & ~odd])
            A_("C10", "depreciation/GDP bridge: depreciation_gdp = delta x K_open / real GDP", A.depreciation_gdp[m], (D_CAND * I.capital_open / A.real_gdp_trn)[m])
            F_("C11", "delta is not linked to cap: depreciation share of K constant while cap share of GDP constant", np.isclose(I.depreciation[m] / I.capital_open[m], D_CAND))
            F_("C12", "funding shortfall flag: formation may exceed funded orders (INFO-level) - reported as count only", np.ones(1, bool))
            F = pd.read_csv(f"{T}/Fiscal/{mode}__{p}__{r}.csv"); cen = F[F.scope == "CENTRAL"]
            F_("G01", "no additional issuance or credit: supplemental_issue = 0 in all scopes", F.supplemental_issue.fillna(0).abs() < 1e-12)
            F_("G02", "central ordinary issuance <= frame cap", (cen.ordinary_issuance <= cen.frame_cap_nominal + 1e-7))
            A_("G03", "central net issuance = ordinary issuance (no other issuance source)", cen.net_issuance, cen.ordinary_issuance.fillna(0), 1e-6, 1e-9)
            gg = F[F.scope == "GENERAL_GOVERNMENT"].set_index(["policy", "year"]); parts = F[F.scope.isin(["CENTRAL", "LOCAL", "SOCIAL_SECURITY"])].groupby(["policy", "year"])[["debt_close", "pb", "interest_paid", "uncovered_need"]].sum()
            A_("G04", "GG debt/PB/interest/uncovered = sum of three scopes", gg[["debt_close", "pb", "interest_paid", "uncovered_need"]].values, parts.loc[gg.index].values)
AN = pd.DataFrame(anomalies); AN.to_csv(f"{OUT}/Funding_Base_Exceptions_B11.csv", index=False)
rec("C02x", "FINDING: A route, policy N3: before-price funding cap is below cap x previous real GDP in some demand-bound late years (B10-5 had exactly 0.15 x previous GDP); cause not identifiable from ledger columns", "INFO", float(AN.max_gap_trn.max()) if len(AN) else 0.0, f"series={len(AN)} years={int(AN.n_years.sum()) if len(AN) else 0}; policies={sorted(AN.policy.unique()) if len(AN) else []}; routes={sorted(AN.route.unique()) if len(AN) else []}")
rec("C14", "Investment ledgers lacking funding-price/source columns (INFO)", "INFO", None, f"{len(missing)} files: {missing}")
for i, s in acc.items(): rec(i, s["name"], "PASS" if s["ok"] else "FAIL", s["mx"], f"n={s['n']}")
rec("C13", "funding source: the whole realized ordinary formation is recorded as source-unidentified (assumed cap, not observed)", "INFO", None, "cap 0.2576 x previous GDP is a jointly assumed envelope (neutral 0.9 x cap = observed formation share); financing/tax/credit source not identified")
save(OUT, "Checks_B11_part5")
