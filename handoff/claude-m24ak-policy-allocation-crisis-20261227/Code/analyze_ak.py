#!/usr/bin/env python3
"""M24ak analysis.  usage: python3 -I -B analyze_ak.py RUNS_DIR OUT_DIR M24AJ_HASHES
RUNS_DIR holds X_<tag>/.  Writes OUT_DIR/{Data,Results}.  Every number comes from run outputs; nothing is zero-filled for a missing run.
Tags: AK_M_<case>_<policy> mainline (M24aj mainline + F allocation connected, cash rule); AK_AC_ F allocation booked as obligation (ACCRUAL);
AK_ACS_ ACCRUAL + crisis suspension; AK_CS_ cash rule + suspension; AK_FZ_ N3 freeze while backlog open; AK_FZE_ N3 freeze in the year
after an event; AK_PS031_ public share 31%; AK_OFF_ regressions with the new switches unset; AK_MT_ payment mechanism check (not a policy value)."""
import hashlib
import sys
from pathlib import Path

import pandas as pd

RUNS, OUT, REFAJ = (Path(a) for a in sys.argv[1:4])
(OUT / "Data").mkdir(parents=True, exist_ok=True)
(OUT / "Results").mkdir(parents=True, exist_ok=True)
P = ("SQ", "F", "N3")
IDX = pd.RangeIndex(2027, 2056)
CASES = (("NONE", "PZ", "平時（イベントなし）", None), ("BG", "BG", "背景ショック", 2028), ("TW", "TW", "台湾有事2027", 2027),
         ("NK", "NA", "南海トラフ2031", 2031), ("CP", "CP", "複合（台湾＋南海）", 2027))
REB_KEY = "ART:f_rebate_cash_benefit"   # name of the adapter transaction in ledger / unpaid_lines


def rd(tag, name):
    f = RUNS / ("X_" + tag) / name
    return pd.read_csv(f) if f.exists() else None


def yr(tag, name):
    d = rd(tag, name)
    return None if d is None or not len(d) else d.set_index("year")


def col(d, n):
    s = d[n].reindex(IDX)
    if s.isna().any():
        raise ValueError(("missing years", n))
    return s


def opt(d, n):
    return d[n].reindex(IDX) if d is not None and n in d else pd.Series(float("nan"), index=IDX)


def done(tag):
    d = rd(tag, "Kernel_ON_Annual.csv")
    return d is not None and int(d.year.max()) == 2055


def annual(tag):
    k, v = yr(tag, "Kernel_ON_Annual.csv"), yr(tag, "Volume_Measure_Annual.csv")
    fs = rd(tag, "Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
    cash, pt = yr(tag, "Cash_Annual.csv"), yr(tag, "Policy_Tax.csv")
    gc = rd(tag, "Native_Government_Cash.csv")
    gc = gc[gc.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year")
    kf = rd(tag, "Kernel_ON_Fiscal.csv")
    scopes = {s: kf[kf.scope == s].set_index("year") for s in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")}
    cr, r = yr(tag, "Credit_Annual.csv"), yr(tag, "Risk_Events.csv")
    bs = rd(tag, "Balance_Sheets.csv")
    a = pd.DataFrame(index=IDX)
    a.index.name = "year"
    a["nominal_gdp"] = col(v, "gdp_nominal")
    a["real_gdp"] = col(v, "real_gdp_constant_price")
    a["capacity"] = col(k, "capacity")
    a["consumption_nominal"] = col(v, "market_consumption_nominal")
    a["consumption_volume"] = col(v, "market_volume_constant_price")
    a["consumption_deflator"] = a.consumption_nominal / a.consumption_volume
    a["household_cash_income"] = col(k, "HH_disposable")
    a["household_cash_income_real"] = a.household_cash_income / a.consumption_deflator
    a["household_deposit"] = col(k, "DEP_HH")
    a["investment_real"] = col(k, "formation_real")
    a["capital_close"] = col(k, "capital_close")
    a["capital_damage_real"] = col(k, "b10_damage")
    a["recovery_backlog_real"] = opt(r, "recovery_backlog_close").fillna(opt(r, "backlog_real")) if r is not None else 0.
    a["public_recon_delivered_real"] = opt(r, "public_recon_delivered_real") if r is not None else 0.
    a["private_recon_delivered_real"] = opt(r, "private_recon_delivered_real") if r is not None else 0.
    a["employed_persons"] = col(k, "labor")
    for n in ("income_tax", "consumption_tax", "corporate_tax"):
        a[n] = col(fs, n)
    a["tax_total"] = a.income_tax + a.consumption_tax + a.corporate_tax + col(fs, "other_tax")
    a["social_contributions"] = col(fs, "social_contributions")
    a["government_primary_expenditure"] = sum(col(scopes[s], "primary_expenditure") for s in scopes)
    a["government_interest"] = sum(col(scopes[s], "interest_paid") for s in scopes)
    a["government_debt"] = col(k, "gg_debt")
    a["government_bond_issuance"] = sum(col(scopes[s], "net_issuance") for s in scopes)
    a["firm_investment_nominal"] = col(k, "I_firm")
    a["government_investment_nominal"] = col(k, "I_gg")
    row = yr(tag, "ROW_Funding.csv")
    a["row_bond_purchase"] = col(row, "issue")
    a["government_deposit"] = col(gc, "deposits_close")
    a["government_net_debt"] = a.government_debt - a.government_deposit
    a["government_unpaid"] = col(gc, "payables_close")
    a["vat_rate_standard"] = col(pt, "rate_standard")
    a["unpaid_all_sectors"] = col(cash, "payables_close")
    a["fin_sector_cash"] = col(cash, "dep_FIN")
    a["fin_dividend_unpaid"] = col(cr, "dividends_payable_close")
    a["row_unpaid"] = col(cash, "pay_ROW")
    x = bs[(bs.sector == "NFC") & (bs.instrument == "LOAN")].set_index("year")
    a["nfc_loans"] = col(x, "close_liability")
    return a


SCEN = []   # (scenario, variant, {policy: tag}, onset)
for s, c, _, onset in CASES:
    SCEN.append((s, "M", {p: f"AK_M_{c}_{p}" for p in P}, onset))
    SCEN.append((s, "AC", {"F": f"AK_AC_{c}_F"}, onset))
for s, c, _, onset in CASES[2:]:
    SCEN.append((s, "ACS", {"F": f"AK_ACS_{c}_F"}, onset))
    SCEN.append((s, "FZ", {"N3": f"AK_FZ_{c}_N3"}, onset))
    SCEN.append((s, "FZE", {"N3": f"AK_FZE_{c}_N3"}, onset))
for s, c, _, onset in CASES[3:]:
    SCEN.append((s, "CS", {"F": f"AK_CS_{c}_F"}, onset))
SCEN.append(("CP", "PS031", {p: f"AK_PS031_CP_{p}" for p in P}, 2027))

ANN = {(s, v, p): annual(t) for s, v, tags, _ in SCEN for p, t in tags.items()}
TAG = {(s, v, p): t for s, v, tags, _ in SCEN for p, t in tags.items()}
A = pd.concat([a.assign(scenario=s, variant=v, policy=p) for (s, v, p), a in ANN.items()])
A = A[["scenario", "variant", "policy"] + [c for c in A.columns if c not in ("scenario", "variant", "policy")]]
A.to_csv(OUT / "Data/Annual_Comparison.csv", float_format="%.10g")

FLOWS = ["real_gdp", "nominal_gdp", "consumption_volume", "consumption_nominal", "household_cash_income", "household_cash_income_real",
         "investment_real", "tax_total", "consumption_tax", "government_primary_expenditure",
         "public_recon_delivered_real", "private_recon_delivered_real"]
STOCK = ["government_debt", "government_net_debt", "government_unpaid", "unpaid_all_sectors", "fin_dividend_unpaid", "household_deposit",
         "capital_close", "recovery_backlog_real", "nfc_loans", "row_unpaid", "fin_sector_cash"]


def refkey(s, v, p):
    """Reference of each variant: the same case and policy in the mainline; ACS is compared with AC (suspension alone)."""
    return (s, "AC", p) if v == "ACS" else (s, "M", p)


summary, contrib = [], []
for (s, v, p), a in ANN.items():
    base = ANN.get(("NONE", "M", p))
    for m in FLOWS + STOCK:
        row = dict(scenario=s, variant=v, policy=p, metric=m, y2045=a[m].loc[2045], y2055=a[m].loc[2055])
        if m in FLOWS:
            row["cumulative_2027_2055"] = a[m].sum()
        if s != "NONE" and v == "M":
            row["minus_peace_2055"] = a[m].loc[2055] - base[m].loc[2055]
            if m in FLOWS:
                row["minus_peace_cumulative"] = (a[m] - base[m]).sum()
        summary.append(row)
    if v != "M":
        r = ANN[refkey(s, v, p)]
        d = a - r
        for m in FLOWS + STOCK:
            contrib.append(dict(scenario=s, policy=p, variant=v, against=refkey(s, v, p)[1], metric=m, y2045=d[m].loc[2045],
                                y2055=d[m].loc[2055], cumulative_2027_2055=d[m].sum() if m in FLOWS else None,
                                largest_abs_annual=d[m].abs().max()))
pd.DataFrame(summary).to_csv(OUT / "Data/Summary.csv", index=False, float_format="%.10g")
pd.DataFrame(contrib).to_csv(OUT / "Data/Contributions.csv", index=False, float_format="%.10g")

gaps = []
for s, v, tags, _ in SCEN:
    if v not in ("M", "PS031"):
        continue
    for p in ("F", "N3"):
        d = ANN[(s, v, p)] - ANN[(s, v, "SQ")]
        for m in ("real_gdp", "nominal_gdp", "consumption_volume", "household_cash_income", "tax_total", "government_debt",
                  "government_unpaid"):
            gaps.append(dict(scenario=s, variant=v, policy=p, minus="SQ", metric=m, y2045=d[m].loc[2045], y2055=d[m].loc[2055],
                             cumulative=d[m].sum() if m not in ("government_debt", "government_unpaid") else None))
pd.DataFrame(gaps).to_csv(OUT / "Data/Policy_Gaps.csv", index=False, float_format="%.10g")

# ---- F allocation ledger ----
alloc = []


def pool_parts(tag):
    """Static counterfactual on the same transactions: broadening output tax less input credit, and the cash-collected share of the year."""
    d = rd(tag, "Common_Base_Annual.csv")
    cb = d.groupby("year")[["output_tax", "input_credit", "net_payable"]].sum()
    first = d.groupby("year").first()
    cb["cash_ratio"] = (first.consumption_tax_cash / first.consumption_tax_accrued).clip(upper=1.)
    cb["medical_net"] = first.medical_net.clip(lower=0.)       # medical broadening (cash-paid base only)
    cb["broadening_net_cash"] = cb.medical_net + cb.net_payable.clip(lower=0.) * cb.cash_ratio
    return cb


for (s, v, p), t in TAG.items():
    if p != "F" or v not in ("M", "AC", "ACS", "CS"):
        continue
    x = rd(t, "F_Rebate_Annual.csv").set_index("year")
    parts = pool_parts(t)
    y = x.copy()
    y["source_medical_net"] = parts.medical_net.reindex(x.source_year).to_numpy()
    y["source_output_tax"] = parts.output_tax.reindex(x.source_year).to_numpy()
    y["source_input_credit"] = parts.input_credit.reindex(x.source_year).to_numpy()
    y["source_cash_ratio"] = parts.cash_ratio.reindex(x.source_year).to_numpy()
    y["source_broadening_net_cash"] = parts.broadening_net_cash.reindex(x.source_year).to_numpy()
    y["rebate_not_executed"] = y.rebate_due - y.rebate_booked                  # no claim is created (cash rule)
    y["rebate_booked_not_paid_in_year"] = y.rebate_booked - y.rebate_cash_paid  # becomes a claim on government (ACCRUAL)
    y["repayment_not_executed"] = y.repayment_due - y.repayment_paid
    alloc.append(y.drop(columns=["basis", "status"]).assign(scenario=s, variant=v, policy=p))
AL = pd.concat(alloc)
AL.rename_axis("year").to_csv(OUT / "Data/F_Allocation_Annual.csv", float_format="%.10g")
tot = []
for (s, v), g in AL.groupby(["scenario", "variant"], sort=False):
    sus = [int(y) for y in g.index[g.suspended.astype(bool)]]
    after = [y for y in g.index if sus and y > max(sus)]
    tot.append(dict(scenario=s, variant=v, first_year=int(g.index.min()), last_year=int(g.index.max()),
                    pool=g.pool.sum(), planned_rebate=g.planned_rebate.sum(), planned_repayment=g.planned_repayment.sum(),
                    rebate_due=g.rebate_due.sum(), rebate_booked=g.rebate_booked.sum(), rebate_cash_paid=g.rebate_cash_paid.sum(),
                    rebate_old_arrears_paid=g.rebate_old_arrears_paid.sum(), rebate_claim_end=g.rebate_arrears_close.iloc[-1],
                    rebate_not_executed=g.rebate_not_executed.sum(), repayment_due=g.repayment_due.sum(),
                    repayment_paid=g.repayment_paid.sum(), deferred_balance_end=g.deferred_balance.iloc[-1],
                    suspended_years=";".join(map(str, sus)), resume_year=int(min(after)) if after else None,
                    free_cash_max=g.free_cash.max()))
pd.DataFrame(tot).to_csv(OUT / "Data/F_Allocation_Totals.csv", index=False, float_format="%.10g")

# ---- N3 rate and activation ledger ----
n3, act = [], []
for (s, v, p), t in TAG.items():
    if p != "N3" or v not in ("M", "FZ", "FZE"):
        continue
    pt, r = yr(t, "Policy_Tax.csv").reindex(IDX), yr(t, "Risk_Events.csv")
    z = pd.DataFrame(dict(scenario=s, variant=v, planned_rate=pt.n3_planned, executed_rate=pt.rate_standard,
                          review=pt.n3_reason, backlog_open=opt(r, "recovery_backlog_open") if r is not None else 0.), index=IDX)
    n3.append(z)
    rise = z.executed_rate.diff() > 1e-9
    deferred = [int(y) for y in z.index[z.review.astype(str).str.startswith("DEFER")]]
    act.append(dict(scenario=s, variant=v,
                    rate_rise_years=";".join(f"{int(y)}:{z.executed_rate.loc[y]:.2f}" for y in z.index[rise]),
                    deferred_years=";".join(map(str, deferred)),
                    first_rise_after_last_deferral=next((int(y) for y in z.index[rise] if deferred and y > max(deferred)), None),
                    largest_single_year_rise=float(z.executed_rate.diff().max()),
                    below_plan_years=int((z.executed_rate < z.planned_rate - 1e-9).sum()),
                    rate_2055=z.executed_rate.loc[2055]))
pd.concat(n3).rename_axis("year").to_csv(OUT / "Data/N3_Rate_Annual.csv", float_format="%.10g")
pd.DataFrame(act).to_csv(OUT / "Data/N3_Activation.csv", index=False, float_format="%.10g")

# ---- recovery ----
rec = []
for (s, v, p), t in TAG.items():
    r = yr(t, "Risk_Events.csv")
    if r is None or "recovery_planned_repair" not in r:
        continue
    x = r.reindex(IDX)[["applied_damage_real", "public_recon_funded_plan_real", "private_recon_funded_plan_real",
                        "public_recon_delivered_real", "private_recon_delivered_real", "recovery_planned_repair",
                        "recovery_actual_repair", "recovery_unexecuted_repair", "recovery_backlog_close", "funded_fraction"]]
    rec.append(x.assign(scenario=s, variant=v, policy=p))
pd.concat(rec).rename_axis("year").to_csv(OUT / "Data/Recovery_Annual.csv", float_format="%.10g")

# ---- payment mechanism check (prescribed pool on the N3 route: NOT a policy value) ----
mt = "AK_MT_CP_N3"
m = rd(mt, "F_Rebate_Annual.csv").set_index("year")
sr = yr(mt, "Surplus_Redemption_Annual.csv").reindex(m.index)
mc = pd.DataFrame(dict(pool=m.pool, free_cash=m.free_cash, rebate_booked=m.rebate_booked, rebate_cash_paid=m.rebate_cash_paid,
                       repayment_scheduled=m.repayment_scheduled, repayment_paid=m.repayment_paid, maturing=m.maturing,
                       surplus_redemption_paid=sr.paid, surplus_redeemable=sr.redeemable, deposit_open=sr.deposit_open,
                       unpaid_open=sr.unpaid_open), index=m.index)
mc.rename_axis("year").to_csv(OUT / "Data/Mechanism_Check.csv", float_format="%.10g")

# ---- checks ----
checks = []


def chk(i, name, value, ok):
    checks.append(dict(id=i, check=name, value=value, result="PASS" if ok else "FAIL"))


def hashes(tag):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (RUNS / ("X_" + tag)).glob("*.csv")}


ref = pd.read_csv(REFAJ)
REF = {t: dict(zip(g.file, g.sha256)) for t, g in ref.groupby("tag")}


def differ(tag, ref_tag, ignore=()):
    x, y = REF[ref_tag], hashes(tag)
    return [f for f in set(x) | set(y) if f not in ignore and x.get(f) != y.get(f)], len(x)


OFF = ["K_CP_SQ", "K_CP_F", "K_CP_N3", "KP_PZ_F", "R_AI_SQ", "R_AI_F", "R_AI_N3", "R_PZ_F", "R_N_CP_F"]
res = [differ("AK_OFF_" + t, t) for t in OFF]
n = sum(len(a) for a, _ in res)
chk("C01", f"新切替を外した9本はM24aj固定出力と一致（不一致ファイル数／{sum(b for _, b in res)}）", n, n == 0)
base_of = {c: ("KP_PZ" if c == "PZ" else "K_" + c) for _, c, _, _ in CASES}
for cid, pol, label in (("C02", ("SQ", "N3"), "F以外の不発：SQ・N3はFの切替を入れてもM24aj本線と一致"),
                        ("C03", ("F",), "F本線（現金の範囲）は経済系列がM24aj本線と一致")):
    res = [differ(f"AK_M_{c}_{p}", f"{base_of[c]}_{p}", ignore=("F_Rebate_Annual.csv",)) for _, c, _, _ in CASES for p in pol]
    n = sum(len(a) for a, _ in res)
    chk(cid, f"{label}（配分台帳以外の不一致ファイル数／{sum(b for _, b in res)}）", n, n == 0)
res = [differ(f"AK_FZ_{c}_N3", f"V_FZ_{c}_N3", ignore=("F_Rebate_Annual.csv",)) for c in ("TW", "NA", "CP")]
n = sum(len(a) for a, _ in res)
chk("C04", "N3凍結（復旧中）はM24aj感度と一致（配分台帳以外の不一致）", n, n == 0)
bad = 0
for s, c, _, _ in CASES:
    for p in ("SQ", "N3"):
        x = rd(f"AK_M_{c}_{p}", "F_Rebate_Annual.csv")
        bad += int(list(x.status) != ["INERT_NOT_F"]) + int((rd(f"AK_M_{c}_{p}", "ledger.csv")["item"] == REB_KEY).sum())
chk("C05", "SQ・N3の配分台帳は不活性で、還元の取引がない（違反数）", bad, bad == 0)
w = float((AL.pool - AL.source_broadening_net_cash).abs().max())
chk("C06", "原資＝同じ取引での広基化の純納付（医療＋教育・住宅賃貸の売上税−仕入控除、現金回収分）（差の最大）", w, w <= 1e-8)
w = float(max((AL.planned_rebate - AL.pool / 2).abs().max(), (AL.planned_repayment - AL.pool / 2).abs().max()))
chk("C07", "予定は原資の50%ずつ（差の最大）", w, w <= 1e-9)
bad = 0
w = 0.
for (s, v), g in AL.groupby(["scenario", "variant"]):
    bad += int(g.source_year.duplicated().sum()) + int(g.released_source_year[g.released_source_year > 0].duplicated().sum())
    bad += int((g.source_year != g.index - 1).sum())
    w = max(w, abs(float(g.deferred_added.sum() - g.deferred_released.sum() - g.deferred_balance.iloc[-1])))
chk("C08", "原資年は1回だけ配分し、繰延の解除も1回（二重配分の数）", bad, bad == 0)
chk("C09", "繰延の増減＝追加−解除（差の最大。消滅も二重計上もない）", w, w <= 1e-8)
x = AL[AL.suspended.astype(bool)]
y = float(x[["rebate_due", "repayment_due", "rebate_booked", "repayment_paid"]].abs().max().max()) if len(x) else 0.
chk("C10", "停止年は還元・償還とも執行しない（最大額）", y, y == 0)
x = AL[AL["mode"] == "CASH"]
w = float((x.rebate_booked + x.repayment_scheduled - x.free_cash).max())
chk("C11", "現金の範囲の規則：計上＋償還は手元現金以内（超過の最大）", w, w <= 1e-9)
w = float((AL.repayment_paid - AL.free_cash).max())
chk("C12", "償還は手元現金と満期の範囲内（超過の最大）", w, max(w, float((AL.repayment_paid - AL.maturing).max())) <= 1e-9)
w = w2 = 0.
for (s, v, p), t in TAG.items():
    if v not in ("AC", "ACS"):
        continue
    x = rd(t, "F_Rebate_Annual.csv").set_index("year")
    led = rd(t, "ledger.csv")
    led = led[led["item"] == REB_KEY]
    if len(led):
        w2 = max(w2, float(((led.payer != "GOV") | (led.payee != "HH")).sum()))
    booked = led.groupby("year").accrued.sum().reindex(x.index, fill_value=0.)
    w = max(w, float((booked - x.rebate_booked).abs().max()))
    roll = x.rebate_arrears_close - x.rebate_arrears_close.shift().fillna(0.) - (x.rebate_booked - x.rebate_cash_paid - x.rebate_old_arrears_paid)
    w = max(w, float(roll.abs().max()))
    ul = rd(t, "unpaid_lines.csv")
    left = ul[ul["item"] == REB_KEY].groupby("year").unpaid.sum().reindex(x.index, fill_value=0.)
    w = max(w, float((left - (x.rebate_booked - x.rebate_cash_paid)).abs().max()))
    paid = led.groupby("year").paid.sum().reindex(x.index, fill_value=0.)
    w = max(w, float((paid - x.rebate_cash_paid).abs().max()))
chk("C13", "義務計上：取引は政府→家計、発生・支払・当年未払が台帳と一致、未払残の増減＝計上−当年払−過年度払（差の最大）", w, w <= 1e-8 and w2 == 0)

w = 0
for s, c, _, _ in CASES[2:]:
    for tag in (f"AK_FZ_{c}_N3",):
        pt, r = yr(tag, "Policy_Tax.csv").reindex(IDX), yr(tag, "Risk_Events.csv").reindex(IDX)
        w += int(((pt.rate_standard.diff() > 1e-9) & (r.recovery_backlog_open > 1e-9)).sum())
chk("C14", "N3凍結（復旧中）：復旧残がある年に税率を上げない（違反年数）", w, w == 0)
steps = [0.10, 0.12, 0.15, 0.18, 0.20]
bad = 0
for (s, v, p), t in TAG.items():
    if p == "N3" and v in ("M", "FZ", "FZE"):
        r = yr(t, "Policy_Tax.csv").reindex(IDX).rate_standard
        for a0, a1 in zip(r.iloc[:-1], r.iloc[1:]):
            if a1 > a0 + 1e-9:   # at most to the next scheduled step: no lump-sum catch-up
                nxt = min((q for q in steps if q > a0 + 1e-9), default=a0)
                bad += int(a1 > nxt + 1e-9)
chk("C15", "N3の再開後は1年に1段まで（一括の引上げ年数）", bad, bad == 0)

on = mc[mc.repayment_paid + mc.rebate_booked > 1e-9]
chk("C16", "機構検証：現金がある年に還元と償還が実行される（実行年数）", len(on), len(on) > 0)
w = float((mc.repayment_paid + mc.surplus_redemption_paid - mc.maturing).max())
chk("C17", "機構検証：F償還＋共通の余剰償還は満期額以内（超過の最大）", w, w <= 1e-8)
free = (mc.deposit_open - mc.unpaid_open).clip(lower=0.)
w = float((mc.repayment_paid + mc.rebate_booked + mc.surplus_redemption_paid - free).max())
chk("C18", "機構検証：還元＋F償還＋余剰償還は前年末の手元現金以内（二重使用なし。超過の最大）", w, w <= 1e-8)
w = float((mc.repayment_paid - mc.repayment_scheduled).abs().max())
chk("C19", "機構検証：予定した償還は全額が現金で支払われる（差の最大）", w, w <= 1e-8)

runs = sorted(set(TAG.values()) | {mt} | {"AK_OFF_" + t for t in OFF})
x = y = w = w2 = w3 = 0.
for t in runs:
    it = rd(t, "Iterations.csv")
    x = max(x, float(it.groupby("year").tail(1)[["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual"]].abs().max().max()))
    y = max(y, int(it.iteration.max()))
    kf = rd(t, "Kernel_ON_Fiscal.csv")
    w = max(w, float(((kf.debt_close - kf.debt_open) - (kf.net_issuance - kf.net_redemption)).abs().max()))
    g = rd(t, "Native_Government_Cash.csv")
    w2 = max(w2, float(g.cash_identity.abs().max()), float(g.fin_deposit_counterparty_residual.abs().max()))
    bb = rd(t, "Balance_Sheets.csv")
    bb = bb[bb.instrument == "BOND"].groupby("year")[["close_asset", "close_liability"]].sum()
    w3 = max(w3, float((bb.close_asset - bb.close_liability).abs().max()))
chk("C20", f"各年の最終反復の残差（{len(runs)}本、許容1e-8）", x, x <= 1e-8)
chk("C21", "反復回数の最大（上限1800）", y, y <= 1800)
chk("C22", "債務増減＝発行−償還", w, w <= 1e-8)
chk("C23", "政府の現金恒等式・銀行の預金負債", w2, w2 <= 1e-8)
chk("C24", "国債の保有合計＝負債合計", w3, w3 <= 1e-8)
x = float(min(a.government_deposit.min() for a in ANN.values()))
chk("C25", "政府預金は負にならない（最小）", x, x >= -1e-8)
x = float(min(ANN[(s, "M", p)].fin_sector_cash.min() for s, _, _, _ in CASES for p in P))
chk("C26", "本線：金融部門の預金は負にならない（最小）", x, x >= -1e-8)
w = 0.
for s, c, _, _ in CASES[1:]:
    cols = ["event_multiplier", "background_factor", "applied_multiplier", "inflation_shock_pp", "damage_tw_real", "damage_nankai_real"]
    b = yr(f"AK_M_{c}_SQ", "Risk_Events.csv")[cols]
    for p in ("F", "N3"):
        w = max(w, float((yr(f"AK_M_{c}_{p}", "Risk_Events.csv")[cols] - b).abs().to_numpy().max()))
chk("C27", "共通ショックは3政策で同一（差の最大）", w, w == 0)
w = sum(int((rd(t, "Risk_Events.csv").set_index("year").recovery_backlog_open.reindex(IDX)[AL[(AL.scenario == s) & (AL.variant == v)].index]
             .gt(1e-8).to_numpy() != AL[(AL.scenario == s) & (AL.variant == v)].suspended.astype(bool).to_numpy()).sum())
        for (s, v, p), t in TAG.items() if p == "F" and v in ("ACS", "CS"))
chk("C28", "配分の停止年＝年初の未復旧が1e-8兆円を超える年（食い違う年数）", w, w == 0)
pd.DataFrame(checks).to_csv(OUT / "Results/Checks.csv", index=False, float_format="%.10g")

pd.DataFrame([dict(tag=d.name[2:], file=f.name, bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
              for d in sorted(RUNS.glob("X_AK_*")) if not d.name.startswith("X_AKS") and done(d.name[2:])
              for f in sorted(d.glob("*.csv"))]).to_csv(OUT / "Results/Raw_Run_Hashes.csv", index=False)
print(pd.DataFrame(checks).to_string(index=False))
print(pd.DataFrame(tot).to_string(index=False))
print(pd.DataFrame(act).to_string(index=False))
