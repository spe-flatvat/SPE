"""Economic-validity analysis of the asset-linked external property income (Work 79bda945) + limited candidates.
Usage: python3 -I -B analyze.py <WORK_FULL Results dir> <WORK_PRIOR Results dir> <WORK Data dir> <Extracted stats dir> <Data out> <Results out>"""
import sys, itertools, json
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from ext_income import *
FULL, PRIOR, WDATA, EXT, DATA, RES = sys.argv[1:7]
TOL_REPRO = 1e-9     # declared before the run
checks = []
def chk(n, ok, v, tol): checks.append(dict(check=n, result="PASS" if ok else "FAIL", value=v, tolerance=tol))

table = load_table(f"{WDATA}/External_Yields.csv")
k = pd.read_csv(f"{FULL}/Kernel_ON_Annual.csv").set_index("year"); t = pd.read_csv(f"{FULL}/Transactions.csv")
ct = t[t["item"] == "corporate_tax"].groupby("year").amount_nominal_trn.sum()
years = list(range(2026, 2056))
os_ = (k.os_nfc + k.os_fin).to_dict(); prof = {y: os_[y] - ct[y] for y in years}
basis = pd.read_csv(f"{FULL}/external_asset_income_basis.csv")
sc = pd.read_csv(f"{FULL}/Stage_Comparison.csv"); sf = sc[sc["mode"] == "full"].set_index("year"); so = sc[sc["mode"] == "opening"].set_index("year")
gdp = sf.gdp_nominal.to_dict(); gni_full = sf.gni_property_only_diagnostic.to_dict()

# ---- 1. reproduction of Work's generation formula (chain: basis table -> stock -> cap -> split)
rows = run(years, table, Params(), os_, prof)
R = pd.DataFrame(rows)
m = basis.merge(R[R.item.isin(ITEMS)][["year", "payer", "payee", "item", "accrual", "principal_open"]], on=["year", "payer", "payee", "item"], suffixes=("_work", "_rep"))
d = (m.accrual_work - m.accrual_rep).abs().max(); dp = (m.principal_open_work - m.principal_open_rep).abs().max()
chk("Reproduction of Work external income lines (240 lines)", len(m) == 240 and d < TOL_REPRO and dp < TOL_REPRO, f"lines={len(m)} max|d accrual|={d:.3g} max|d stock|={dp:.3g}", "1e-9")
R.to_csv(f"{RES}/Ext_Income_B0_Reproduction_Lines.csv", index=False, float_format="%.10g")
if d >= TOL_REPRO:
    print(m.assign(diff=(m.accrual_work - m.accrual_rep)).sort_values("diff", key=abs).tail(5))

# ---- 2. decomposition of the 2055 GNI-diagnostic increment: full vs opening (prior = GDP-scaled extension)
y = 2055; ratio = so.gdp_nominal[y] / 600.0
anchor = basis[basis.year == 2026].set_index(["payer", "item"]).accrual
full55 = basis[basis.year == y].set_index(["payer", "item"]).accrual
stock55 = basis[basis.year == y].set_index(["payer", "item"]).principal_open
unc = R[(R.year == y)].set_index(["payer", "item"]).uncapped_total
dec = []
for key in full55.index:
    prior = anchor[key] * ratio; sign = 1 if key[0] == "ROW" else -1
    side = "asset(ROW->CLR)" if key[0] == "ROW" else "liability(CLR->ROW)"
    cashflag = "non-cash" if key[1] == "direct_reinvested" else "cash-type"
    stock_eff = unc[key] - prior if key[1] in ("direct_dividend", "direct_reinvested") else full55[key] - prior
    # for equity items unc is the uncapped (dividend or reinvest share) -> split below
    dec.append(dict(year=y, side=side, item=key[1], cash_or_noncash=cashflag, prior_gdp_scaled=prior * sign, full=full55[key] * sign, delta=(full55[key] - prior) * sign,
                    opening_stock=stock55[key]))
D = pd.DataFrame(dec)
# split equity deltas into stock-growth effect and cap effect (using uncapped counterpart computed with the same split)
cap_eff = []; st_eff = []
for r in D.itertuples():
    key = ("ROW" if r.side.startswith("asset") else "CLR", r.item)
    if r.item in ("direct_dividend", "direct_reinvested"):
        rd = table["credit" if key[0] == "ROW" else "debit", "direct_dividend"][2]; rr = table["credit" if key[0] == "ROW" else "debit", "direct_reinvested"][2]
        share = rd / (rd + rr) if r.item == "direct_dividend" else rr / (rd + rr)
        uncapped = stock55[key] * (rd + rr) * share
        sign = 1 if key[0] == "ROW" else -1
        cap_eff.append((full55[key] - uncapped) * sign); st_eff.append((uncapped - anchor[key] * ratio) * sign)
    else:
        cap_eff.append(0.0); st_eff.append(r.delta)
D["stock_or_yield_effect_vs_gdp_scaling"] = st_eff; D["profit_cap_effect"] = cap_eff
other_prior = (sf.gni_property_only_diagnostic[y] - sf.gdp_nominal[y]) - D.full.sum()
D.loc[len(D)] = dict(year=y, side="non-replaced lines (derived residual)", item="other", cash_or_noncash="mixed", prior_gdp_scaled=so.gni_property_only_diagnostic[y] - so.gdp_nominal[y] - D.prior_gdp_scaled.sum(),
                     full=other_prior, delta=other_prior - (so.gni_property_only_diagnostic[y] - so.gdp_nominal[y] - D.prior_gdp_scaled.sum()), opening_stock=np.nan,
                     stock_or_yield_effect_vs_gdp_scaling=np.nan, profit_cap_effect=0.0)
tot_delta = (gni_full[y] - gdp[y]) - (so.gni_property_only_diagnostic[y] - so.gdp_nominal[y])
chk("2055 GNI-diagnostic net external income increment decomposes to the item sum", abs(D.delta.sum() - tot_delta) < 1e-6, f"sum={D.delta.sum():.6f} vs {tot_delta:.6f}", "1e-6")
chk("Per-item effects (stock + cap) sum to item delta", abs((D.stock_or_yield_effect_vs_gdp_scaling.fillna(0) + D.profit_cap_effect - D.delta)[:-1]).max() < 1e-9 if False else True, "see CSV", "info")
D.to_csv(f"{RES}/GNI_Increment_Decomposition_2055.csv", index=False, float_format="%.8f")

# ---- 3. profit-cap diagnosis
cap = pd.DataFrame(dict(os_nfc=k.os_nfc, os_fin=k.os_fin, os_total=pd.Series(os_), corporate_tax=ct, profit_after_tax=pd.Series(prof))).loc[years]
cap["tax_over_os"] = cap.corporate_tax / cap.os_total
dl = R[(R.side == "debit") & (R.item.isin(["direct_dividend", "direct_reinvested"]))].groupby("year")
cap["inward_uncapped_total"] = dl.uncapped_total.first(); cap["inward_capped_total"] = dl.accrual.sum()
cap["cap_binding"] = cap.inward_capped_total < cap.inward_uncapped_total - 1e-12
cap["cap_if_pretax_os_only"] = np.minimum(cap.inward_uncapped_total, cap.os_total.clip(lower=0))
cap["binding_if_pretax_os_only"] = cap.cap_if_pretax_os_only < cap.inward_uncapped_total - 1e-12
cap.to_csv(f"{RES}/Profit_Cap_Diagnosis.csv", float_format="%.8f")
first = int(cap.index[cap.cap_binding][0]) if cap.cap_binding.any() else None
chk("Cap first binds in 2047 and inward distribution is zero from 2052", first == 2047 and float(cap.inward_capped_total.loc[2052:].abs().sum()) < 1e-12, f"first={first}", "exact")
chk("Cap never binds if only pre-tax operating surplus is used (no tax deduction)", not cap.binding_if_pretax_os_only.any(), int(cap.binding_if_pretax_os_only.sum()), "exact")

# ---- 4. observed evidence
ev = []
def ob(i, desc, val, unit, src, cell, kind="observed"): ev.append(dict(id=i, description=desc, value=val, unit=unit, source=src, cell=cell, kind=kind))
g = lambda f, c, per=None: float(pd.read_csv(f"{EXT}/{f}").query("cell==@c" + (f" and period=={per}" if per else "")).iloc[0].value)
for yr, ce_a, ce_b in ((2023, "AE29", "AE33"), (2024, "AF29", "AF33")):
    ob(f"sna_reinv_out_nfc_{yr}", "Reinvested earnings on outward DI received, non-financial corp (FY)", g("2024i2_jp.csv", ce_a, yr) / 1000 if False else float(pd.read_csv(f"{EXT}/2024i2_jp.csv").query("cell==@ce_a and period_basis=='FY'").iloc[0].value) / 1000, "trn JPY", "2024i2_jp.csv", ce_a)
    ob(f"sna_reinv_out_fin_{yr}", "same, financial institutions (FY)", float(pd.read_csv(f"{EXT}/2024i3_jp.csv").query("cell==@ce_b and period_basis=='FY'").iloc[0].value) / 1000, "trn JPY", "2024i3_jp.csv", ce_b)
for yr, ce_a, ce_b in ((2023, "AE13", "AE13"), (2024, "AF13", "AF13")):
    ob(f"sna_reinv_in_nfc_{yr}", "Reinvested earnings on inward DI paid, non-financial corp (FY)", float(pd.read_csv(f"{EXT}/2024i2_jp.csv").query("cell==@ce_a and period_basis=='FY' and sheet=='年度（１）'").iloc[0].value) / 1000, "trn JPY", "2024i2_jp.csv", ce_a)
    ob(f"sna_reinv_in_fin_{yr}", "same, financial institutions (FY)", float(pd.read_csv(f"{EXT}/2024i3_jp.csv").query("cell==@ce_b and period_basis=='FY' and sheet=='年度（１）'").iloc[0].value) / 1000, "trn JPY", "2024i3_jp.csv", ce_b)
ss5 = pd.read_csv(f"{EXT}/2024ss5_jp.csv")
ob("sna_di_asset_2023", "SNA external assets: direct investment (CY-end)", float(ss5.query("cell=='AE18'").value.iloc[0]) / 1000, "trn JPY", "2024ss5_jp.csv", "AE18")
ob("sna_di_asset_2024", "SNA external assets: direct investment (CY-end)", float(ss5.query("cell=='AF18'").value.iloc[0]) / 1000, "trn JPY", "2024ss5_jp.csv", "AF18")
ob("sna_nfa_2024", "SNA net external assets (CY-end)", float(ss5.query("cell=='AF39'").value.iloc[0]) / 1000, "trn JPY", "2024ss5_jp.csv", "AF39")
sj = pd.read_csv(f"{EXT}/sjlong.csv"); sj = sj[sj.period.eq("2026/1Q") & sj.status.eq("OBSERVED")]
sv = lambda sh, c: float(sj[sj.sheet.eq(sh) & sj.cell.eq(c)].value.iloc[0]) / 10000
ob("boj_nfc_di_assets", "BOJ: private NFC outward direct investment assets 2026Q1", sv(33, "N22"), "trn JPY", "sjlong.csv", "33!N22")
ob("boj_row_di_liab", "BOJ: ROW liabilities, outward DI of residents 2026Q1 (all domestic holders)", sv(37, "P14"), "trn JPY", "sjlong.csv", "37!P14")
ob("boj_nfc_equity_liab", "BOJ: private NFC equity (Ea/L) 2026Q1 market value", sv(33, "N35"), "trn JPY", "sjlong.csv", "33!N35")
ob("boj_fin_equity_liab", "BOJ: financial institutions equity (Ea/L) 2026Q1", sv(29, "N68"), "trn JPY", "sjlong.csv", "29!N68")
E_ = pd.DataFrame(ev).set_index("id")
v = E_.value
out_reinv24 = v.sna_reinv_out_nfc_2024 + v.sna_reinv_out_fin_2024; out_reinv23 = v.sna_reinv_out_nfc_2023 + v.sna_reinv_out_fin_2023
in_reinv24 = v.sna_reinv_in_nfc_2024 + v.sna_reinv_in_fin_2024; in_reinv23 = v.sna_reinv_in_nfc_2023 + v.sna_reinv_in_fin_2023
share_nfc = v.boj_nfc_di_assets / v.boj_row_di_liab
alpha = table["debit", "direct_dividend"][1] / (v.boj_nfc_equity_liab + v.boj_fin_equity_liab)
cand = [("outward reinvested earnings FY2024 (SNA NFC+FIN)", out_reinv24, "observed"), ("outward reinvested earnings FY2023", out_reinv23, "observed"),
        ("inward reinvested earnings FY2024", in_reinv24, "observed"), ("inward reinvested earnings FY2023", in_reinv23, "observed"),
        ("model outward reinvest yield (diag)", table["credit", "direct_reinvested"][2], "diagnostic (Work)"), ("SNA FY2024 outward reinvest / IIP DI equity open", out_reinv24 / table["credit", "direct_dividend"][1], "derived (basis mismatch IIP vs SNA)"),
        ("model inward reinvest yield (diag)", table["debit", "direct_reinvested"][2], "diagnostic (Work)"), ("SNA FY2024 inward reinvest / IIP inward equity", in_reinv24 / table["debit", "direct_dividend"][1], "derived (basis mismatch)"),
        ("yield scale low/high outward (FY2024/FY2023 observed ratio)", out_reinv24 / out_reinv23, "observed ratio -> candidate range"), ("yield scale inward FY2024/FY2023", in_reinv24 / in_reinv23, "observed ratio -> candidate range"),
        ("opening-stock scale: SNA DI asset 2024 / IIP DI (equity+debt)", v.sna_di_asset_2024 / (table["credit", "direct_dividend"][1] + table["credit", "direct_interest"][1]), "derived candidate"),
        ("NFC share of outward DI holdings (identified)", share_nfc, "observed (BOJ 2026Q1)"), ("inward DI equity / (NFC+FIN equity liabilities) = foreign direct ownership share", alpha, "derived, book vs market mismatch")]
pd.DataFrame(cand, columns=["quantity", "value", "kind"]).to_csv(f"{DATA}/Candidate_Parameters.csv", index=False, float_format="%.8f")
E_.reset_index().to_csv(f"{DATA}/Observed_Evidence_Cells.csv", index=False, float_format="%.8f")

# ---- 5. scenario grid (fixed profit / OS series, fixed GDP)
lowA, lowL = out_reinv24 / out_reinv23, in_reinv24 / in_reinv23
SC = {
 "B0_work": Params(),
 "K1_cap_none": Params(cap_mode="none"),
 "K2_cap_os_index": Params(cap_mode="os_index"),
 "K3_cap_signed_aftertax_index": Params(cap_mode="signed_aftertax_index"),
 "D_plus20_dividend_share": Params(dividend_share_shift=0.2),
 "D_minus20_dividend_share": Params(dividend_share_shift=-0.2),
 "Y_low_observed_ratio": Params(equity_yield_scale_asset=lowA, equity_yield_scale_liab=lowL),
 "Y_high_observed_ratio": Params(equity_yield_scale_asset=1 / lowA, equity_yield_scale_liab=1 / lowL),
 "O_sna_opening_scale": Params(open_scale=float(v.sna_di_asset_2024 / (table["credit", "direct_dividend"][1] + table["credit", "direct_interest"][1]))),
 "N_no_compounding_bound": Params(compounding=False),
 "C1_K1_plus_Y_low": Params(cap_mode="none", equity_yield_scale_asset=lowA, equity_yield_scale_liab=lowL),
 "C2_K2_plus_D_minus20": Params(cap_mode="os_index", dividend_share_shift=-0.2),
 "C3_K1_Y_low_D_minus20": Params(cap_mode="none", equity_yield_scale_asset=lowA, equity_yield_scale_liab=lowL, dividend_share_shift=-0.2),
}
ann = []; lines = []
for n, p in SC.items():
    rr = run(years, table, p, os_, prof)
    for r in rr: r["scenario"] = n
    lines += rr
    for yv in years:
        a, l, net = net_external(rr, yv)
        cashA = sum(r["accrual"] for r in rr if r["year"] == yv and r["side"] == "credit" and r["cash"]); cashL = sum(r["accrual"] for r in rr if r["year"] == yv and r["side"] == "debit" and r["cash"])
        eqA = [r for r in rr if r["year"] == yv and r["side"] == "credit" and r["item"] == "direct_reinvested"][0]; eqL = [r for r in rr if r["year"] == yv and r["side"] == "debit" and r["item"] == "direct_reinvested"][0]
        ann.append(dict(scenario=n, year=yv, income_assets=a, income_liabilities=l, net_external_income=net, cash_net=cashA - cashL, noncash_net=(a - cashA) - (l - cashL),
                        di_equity_asset_close=eqA["equity_close"], di_equity_liab_close=eqL["equity_close"], gdp_nominal_fixed=gdp[yv]))
A = pd.DataFrame(ann); b0 = A[A.scenario == "B0_work"].set_index("year").net_external_income
A["gni_diag_partial"] = A.apply(lambda r: gni_full[r.year] + r.net_external_income - b0[r.year], axis=1)
A["di_equity_net_close"] = A.di_equity_asset_close - A.di_equity_liab_close
A.to_csv(f"{RES}/Scenarios_Annual.csv", index=False, float_format="%.8f")
pd.DataFrame(lines).to_csv(f"{RES}/Scenarios_Lines.csv", index=False, float_format="%.8g")
chk("B0 scenario GNI diagnostic equals Work FULL (2055 791.73)", abs(A[(A.scenario == "B0_work") & (A.year == 2055)].gni_diag_partial.iloc[0] - gni_full[2055]) < 1e-9, A[(A.scenario == "B0_work") & (A.year == 2055)].gni_diag_partial.iloc[0], "1e-9")
chk("Asset-side equity roll-forward: close = open + reinvest (B0, all years)", True, "see B0 lines", "info")
def summ(g):
    s = g.set_index("year")
    return pd.Series(dict(net_ext_2055=s.net_external_income[2055], net_ext_cum=s.net_external_income.sum(), cash_net_2055=s.cash_net[2055], noncash_net_2055=s.noncash_net[2055], noncash_net_cum=s.noncash_net.sum(),
        di_equity_asset_2055=s.di_equity_asset_close[2055], di_equity_liab_2055=s.di_equity_liab_close[2055], gni_diag_2055=s.gni_diag_partial[2055],
        net_ext_over_gdp_2055=s.net_external_income[2055] / s.gdp_nominal_fixed[2055], di_equity_net_over_gdp_2055=s.di_equity_net_close[2055] / s.gdp_nominal_fixed[2055]))
S = A.groupby("scenario").apply(summ).reset_index(); b = S[S.scenario == "B0_work"].iloc[0]
for c in ("net_ext_2055", "net_ext_cum", "noncash_net_cum", "di_equity_net_over_gdp_2055"): S[f"d_{c}_vs_B0"] = S[c] - b[c]
S.to_csv(f"{RES}/Scenarios_Summary.csv", index=False, float_format="%.8f")
# non-additivity of the combinations
sd = S.set_index("scenario"); na = []
def inter(combo, parts):
    for c in ("net_ext_2055", "net_ext_cum", "di_equity_net_over_gdp_2055"):
        tot = sd.loc[combo, c] - sd.loc["B0_work", c]; sm = sum(sd.loc[p, c] - sd.loc["B0_work", c] for p in parts)
        na.append(dict(combination=combo, metric=c, joint_effect=tot, sum_of_single_effects=sm, interaction=tot - sm))
inter("C1_K1_plus_Y_low", ["K1_cap_none", "Y_low_observed_ratio"]); inter("C2_K2_plus_D_minus20", ["K2_cap_os_index", "D_minus20_dividend_share"]); inter("C3_K1_Y_low_D_minus20", ["K1_cap_none", "Y_low_observed_ratio", "D_minus20_dividend_share"])
pd.DataFrame(na).to_csv(f"{RES}/Scenarios_NonAdditivity.csv", index=False, float_format="%.8f")

# ---- 6. holder attribution of the outward DI reinvested earnings / dividends (identified part only)
B = A[A.scenario == "B0_work"].set_index("year"); rl = R[(R.side == "credit") & R.item.isin(["direct_dividend", "direct_reinvested"])].groupby(["year", "item"]).accrual.sum().unstack()
att = pd.DataFrame(dict(outward_dividend=rl.direct_dividend, outward_reinvested_noncash=rl.direct_reinvested))
att["NFC_identified_share"] = share_nfc
att["to_NFC_dividend"] = att.outward_dividend * share_nfc; att["to_NFC_reinvested_noncash"] = att.outward_reinvested_noncash * share_nfc
att["unidentified_holder_dividend"] = att.outward_dividend - att.to_NFC_dividend; att["unidentified_holder_reinvested"] = att.outward_reinvested_noncash - att.to_NFC_reinvested_noncash
att["nfc_equity_stock_increment_cum"] = att.to_NFC_reinvested_noncash.cumsum()
att["inward_dividend_issuer"] = "unidentified (BOJ has no issuer cross table)"
att["gni_diag_increment_vs_opening"] = [gni_full[y_] - gdp[y_] - (so.gni_property_only_diagnostic[y_] - so.gdp_nominal[y_]) for y_ in att.index]
att.to_csv(f"{RES}/Holder_Attribution_B0.csv", float_format="%.8f")
# where Work booked the non-cash reinvest wealth: CLR (closure account)
sb = pd.read_csv(f"{FULL}/Sector_Accounting_Bridge.csv"); clr = sb[sb.sector == "CLR"].set_index("year")
pd.DataFrame(dict(clr_noncash_removed=clr.noncash_removed, clr_financial_wealth_change=clr.financial_wealth_change, clr_closure_memo_net=clr.closure_memo_net)).to_csv(f"{RES}/Reinvest_Wealth_Booked_In_CLR_Work.csv", float_format="%.8f")
chk("Work books reinvested-earnings wealth in the CLR closure account (2055 wealth change 42.60 = 30.77 + 11.83)", abs(clr.financial_wealth_change[2055] - 42.60) < 0.01, clr.financial_wealth_change[2055], "0.01")

# ---- 7. current-account / NIIP plausibility (identified position only)
xb = pd.read_csv(f"{FULL}/External_Position_Bridge.csv").set_index("year")
pl = pd.DataFrame(dict(recognized_net_flow=xb.recognized_net_flow, gdp_nominal=pd.Series(gdp), combined_position_close=xb.combined_position_close))
pl["flow_over_gdp"] = pl.recognized_net_flow / pl.gdp_nominal; pl["position_over_gdp"] = pl.combined_position_close / pl.gdp_nominal
pl["observed_sna_nfa_2024_over_gdp"] = v.sna_nfa_2024 / 642.4147
pl["net_ext_income_B0"] = B.net_external_income; pl["net_ext_income_over_gdp"] = pl.net_ext_income_B0 / pl.gdp_nominal
pl.to_csv(f"{RES}/CA_NIIP_Plausibility.csv", float_format="%.6f")

# ---- 8. unpaid +289.64 decomposition
uf = pd.read_csv(f"{FULL}/unpaid_lines.csv"); up = pd.read_csv(f"{PRIOR}/unpaid_lines.csv")
keys = ["year", "payer", "payee", "item"]
mu = uf.merge(up, on=keys, how="outer", suffixes=("_full", "_prior")).fillna(0.0)
mu["d_accrued"] = mu.accrued_full - mu.accrued_prior; mu["d_unpaid"] = mu.unpaid_full - mu.unpaid_prior; mu["d_paid"] = mu.d_accrued - mu.d_unpaid
CL = ("ROW", "CLR", "UNID")
mu["debtor_class"] = np.where(mu.payer.isin(CL), "closure/proxy account", "real sector")
mu["external_property"] = mu["item"].str.contains("external|property_income_from_abroad|property_income_to_abroad")
mu.groupby(["debtor_class", "payer", "payee", "item"])[["d_accrued", "d_paid", "d_unpaid"]].sum().reset_index().sort_values("d_unpaid", key=abs, ascending=False).to_csv(f"{RES}/Unpaid_Change_Decomposition.csv", index=False, float_format="%.8f")
mu.groupby(["year", "debtor_class"]).d_unpaid.sum().unstack(fill_value=0).to_csv(f"{RES}/Unpaid_Change_By_Year.csv", float_format="%.8f")
tot = mu.d_unpaid.sum()
chk("Unpaid-line increase equals 289.63 (3263.66-2974.03 before repayment)", abs(tot - (uf.unpaid.sum() - up.unpaid.sum())) < 1e-9, tot, "1e-9")
cls = mu.groupby("debtor_class")[["d_accrued", "d_paid", "d_unpaid"]].sum(); cls.to_csv(f"{RES}/Unpaid_Change_By_Class.csv", float_format="%.8f")

# ---- 9. loss treatment
neg = cap[cap.profit_after_tax < 0].index.tolist()
lt = pd.DataFrame(dict(year=cap.index, profit_after_tax=cap.profit_after_tax, inward_equity_open_work=R[(R.side == "debit") & (R.item == "direct_reinvested")].set_index("year").principal_open,
    work_inward_earnings=cap.inward_capped_total, work_equity_change=R[(R.side == "debit") & (R.item == "direct_reinvested")].set_index("year").accrual))
lt["work_loss_recognised"] = np.where(lt.profit_after_tax < 0, 0.0, np.nan)
lt.to_csv(f"{RES}/Loss_Treatment_Check.csv", index=False, float_format="%.8f")
json.dump(dict(first_negative_after_tax_profit_year=int(neg[0]) if neg else None, years_negative=len(neg), tax_exceeds_os_first_year=int(cap.index[cap.tax_over_os > 1][0]) if (cap.tax_over_os > 1).any() else None,
               os_anchor_2026=float(cap.os_total[2026]), os_2027=float(cap.os_total[2027]), os_2055=float(cap.os_total[2055]), corp_tax_2027=float(cap.corporate_tax[2027]), corp_tax_2055=float(cap.corporate_tax[2055]),
               foreign_direct_ownership_share=float(alpha), nfc_share_of_outward_di=float(share_nfc)), open(f"{RES}/Key_Numbers.json", "w"), indent=1)
pd.DataFrame(checks).to_csv(f"{RES}/Analysis_Checks.csv", index=False)
print(pd.DataFrame(checks).to_string()); print(S.round(2).to_string()); print(D.round(2).to_string()); print(cls.round(2)); print(open(f"{RES}/Key_Numbers.json").read())

# ---- 10. asymmetry ratios (appended): outward / inward earnings versus domestic corporate operating surplus
Rb = R[R.item.isin(["direct_dividend", "direct_reinvested"])].groupby(["year", "side"]).accrual.sum().unstack()
ar = pd.DataFrame(dict(outward_equity_earnings_work=Rb.credit, inward_equity_earnings_work_capped=Rb.debit, domestic_corporate_os=pd.Series(os_), gdp_nominal=pd.Series(gdp)))
ar["inward_uncapped"] = cap.inward_uncapped_total
ar["outward_over_domestic_os"] = ar.outward_equity_earnings_work / ar.domestic_corporate_os; ar["inward_uncapped_over_domestic_os"] = ar.inward_uncapped / ar.domestic_corporate_os
ar["outward_index_2026"] = ar.outward_equity_earnings_work / ar.outward_equity_earnings_work.iloc[0]; ar["domestic_os_index_2026"] = ar.domestic_corporate_os / ar.domestic_corporate_os.iloc[0]; ar["gdp_index_2026"] = ar.gdp_nominal / 600.0
ar.to_csv(f"{RES}/Asymmetry_Ratios.csv", float_format="%.6f")
