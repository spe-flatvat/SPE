#!/usr/bin/env python3
"""M24aj analysis.  usage: python3 -I -B analyze_aj.py RUNS_DIR OUT_DIR M24AH_HASHES M24AI_HASHES LOGS_DIR
RUNS_DIR holds X_<tag>/ (final M24aj runs).  LOGS_DIR holds <tag>.log (Execution.log of the S_ strict runs).
Writes OUT_DIR/{Data,Results}.  Every number comes from run outputs; a stopped run has no values (never zero-filled).
Tags: K_ new candidate; KP_ peacetime with the new switches; R_AI_/R_PZ_/R_N_ regressions (R_N_ = M24ai setting);
V_ sensitivities; DD_ dividend limit only; DR_ funded recovery only; S_ new candidate without the ROW supplement."""
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

RUNS, OUT, REFAH, REFAI, LOGS = (Path(a) for a in sys.argv[1:6])
(OUT / "Data").mkdir(parents=True, exist_ok=True)
(OUT / "Results").mkdir(parents=True, exist_ok=True)
P = ("SQ", "F", "N3")
IDX = pd.RangeIndex(2027, 2056)
CASES = (("BG", "BG", "背景ショック", 2028), ("TW", "TW", "台湾有事2027", 2027), ("NK", "NA", "南海トラフ2031", 2031),
         ("CP", "CP", "複合（台湾＋南海）", 2027))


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
    """Column that exists only when the feature ran: absent stays blank, never zero."""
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
    sb = rd(tag, "Sector_Book.csv")
    bs = rd(tag, "Balance_Sheets.csv")
    row, cr, r = yr(tag, "ROW_Funding.csv"), yr(tag, "Credit_Annual.csv"), yr(tag, "Risk_Events.csv")

    def book(sector, instrument, side):
        x = sb[(sb.sector == sector) & (sb.instrument == instrument)].set_index("year")
        return col(x, side)

    a = pd.DataFrame(index=IDX)
    a.index.name = "year"
    a["nominal_gdp"] = col(v, "gdp_nominal")
    a["real_gdp"] = col(v, "real_gdp_constant_price")
    a["capacity"] = col(k, "capacity")
    a["consumption_nominal"] = col(v, "market_consumption_nominal")
    a["consumption_volume"] = col(v, "market_volume_constant_price")
    a["consumption_deflator"] = a.consumption_nominal / a.consumption_volume
    a["household_cash_income"] = col(k, "HH_disposable")
    a["household_cash_income_real"] = a.household_cash_income / (a.consumption_nominal / a.consumption_volume)
    a["household_deposit"] = col(k, "DEP_HH")
    a["investment_real"] = col(k, "formation_real")
    a["firm_investment_nominal"] = col(k, "I_firm")
    a["government_investment_nominal"] = col(k, "I_gg")
    a["capital_close"] = col(k, "capital_close")
    a["capital_damage_real"] = col(k, "b10_damage")
    a["capital_repair_real"] = col(k, "capital_close") - col(k, "capital_open") - col(k, "formation_real") \
        + col(k, "b10_depreciation") + col(k, "b10_damage") if "b10_depreciation" in k else col(k, "b10_repair")
    a["capital_repair_real"] = opt(r, "recovery_actual_repair").fillna(opt(r, "applied_repair_real")) if r is not None else 0.
    a["recovery_backlog_real"] = opt(r, "recovery_backlog_close").fillna(opt(r, "backlog_real")) if r is not None else 0.
    a["public_recon_delivered_real"] = opt(r, "public_recon_delivered_real") if r is not None else 0.
    a["private_recon_delivered_real"] = opt(r, "private_recon_delivered_real")
    a["employed_persons"] = col(k, "labor")
    a["tax_total"] = sum(col(fs, n) for n in ("income_tax", "consumption_tax", "corporate_tax", "other_tax"))
    a["social_contributions"] = col(fs, "social_contributions")
    a["government_primary_expenditure"] = sum(col(scopes[s], "primary_expenditure") for s in scopes)
    a["government_interest"] = sum(col(scopes[s], "interest_paid") for s in scopes)
    a["government_debt"] = col(k, "gg_debt")
    a["government_deposit"] = col(gc, "deposits_close")
    a["government_net_debt"] = a.government_debt - a.government_deposit
    a["government_bond_issuance"] = sum(col(scopes[s], "net_issuance") for s in scopes)
    a["government_unpaid"] = col(gc, "payables_close")
    a["vat_rate_standard"] = col(pt, "rate_standard")
    a["unpaid_all_sectors"] = col(cash, "payables_close")
    a["fin_sector_cash"] = col(cash, "dep_FIN")
    # Cash_Annual has a pay_<sector> entry only when that sector has an arrears line; the sum must still equal payables_close.
    pay = cash[[c for c in cash.columns if c.startswith("pay_")]].reindex(IDX).fillna(0.)
    if (pay.sum(axis=1) - col(cash, "payables_close")).abs().max() > 1e-6:
        raise ValueError(("sector payables do not add up", tag))
    a["fin_sector_unpaid"] = pay["pay_FIN"] if "pay_FIN" in pay else 0.
    a["fin_dividend_unpaid"] = col(cr, "dividends_payable_close")
    a["fin_dividend_paid"] = col(cr, "dividends_paid")
    a["bank_bonds"] = book("BANK", "BOND", "asset")
    a["bank_loans"] = book("BANK", "LOAN", "asset")
    a["bank_reserves"] = book("BANK", "RESERVES", "asset")
    a["bank_deposit_liability"] = book("BANK", "DEP", "liability")
    a["bank_fund_liability"] = book("BANK", "FUND", "liability")
    a["insurer_pension_bonds"] = book("INS_PENSION", "BOND", "asset")
    a["insurer_pension_fund_liability"] = book("INS_PENSION", "FUND", "liability")
    a["boj_bonds"] = book("BOJ", "BOND", "asset")
    x = bs[(bs.sector == "NFC") & (bs.instrument == "LOAN")].set_index("year")
    a["nfc_loans"] = col(x, "close_liability")
    a["row_bond_purchase"] = col(row, "issue")
    a["row_bond_purchase_fin"] = col(row, "fin_issue")
    a["row_bond_outstanding"] = col(row, "row_bond_face")
    a["row_bond_overdue"] = col(row, "principal_overdue") + col(row, "coupon_overdue")
    a["row_unpaid"] = col(cash, "pay_ROW")
    return a


SCEN = [("NONE", "平時（イベントなし）", "K", {p: f"KP_PZ_{p}" for p in P}, None)]
for s, c, label, onset in CASES:
    SCEN.append((s, label, "K", {p: f"K_{c}_{p}" for p in P}, onset))
    SCEN.append((s, label, "M24ai", {p: f"R_N_{c}_{p}" for p in P}, onset))
SCEN.append(("NONE", "平時（イベントなし）", "M24ai", {p: f"R_PZ_{p}" for p in P}, None))
for s, c, label, onset in CASES[1:]:
    SCEN.append((s, label, "FZ", {"N3": f"V_FZ_{c}_N3"}, onset))
SCEN.append(("CP", "複合（台湾＋南海）", "PS075", {p: f"V_PS_CP_{p}" for p in P}, 2027))
for s, c, label, onset in CASES[2:]:
    SCEN.append((s, label, "DIV_ONLY", {p: f"DD_{c}_{p}" for p in P}, onset))
    SCEN.append((s, label, "FUNDED_ONLY", {p: f"DR_{c}_{p}" for p in P}, onset))

ANN = {(s, v, p): annual(t) for s, _, v, tags, _ in SCEN for p, t in tags.items()}
TAG = {(s, v, p): t for s, _, v, tags, _ in SCEN for p, t in tags.items()}
A = pd.concat([a.assign(scenario=s, variant=v, policy=p) for (s, v, p), a in ANN.items()])
A = A[["scenario", "variant", "policy"] + [c for c in A.columns if c not in ("scenario", "variant", "policy")]]
A.to_csv(OUT / "Data/Annual_Comparison.csv", float_format="%.10g")

FLOWS = ["real_gdp", "nominal_gdp", "consumption_volume", "consumption_nominal", "household_cash_income",
         "household_cash_income_real", "investment_real", "capital_damage_real", "capital_repair_real",
         "government_primary_expenditure", "tax_total", "row_bond_purchase"]
STOCK = ["government_debt", "government_unpaid", "capital_close", "recovery_backlog_real", "household_deposit",
         "fin_sector_cash", "fin_sector_unpaid", "fin_dividend_unpaid", "nfc_loans", "bank_loans", "bank_bonds",
         "bank_reserves", "bank_deposit_liability", "row_bond_outstanding", "row_unpaid", "unpaid_all_sectors"]
PCT = ["real_gdp", "consumption_volume", "household_cash_income_real", "investment_real", "capital_close"]


def recovery_year(gap, onset):
    g = gap.loc[onset:]
    if g.min() >= -.005:
        return "下落が0.5%以内"
    for y in range(int(g.idxmin()) + 1, 2056):
        if (g.loc[y:] >= -.005).all():
            return str(y)
    return "未回復"


summary = []
for s, label, v, tags, onset in SCEN:
    for p in tags:
        a = ANN[(s, v, p)]
        base = ANN.get(("NONE", "K" if v != "M24ai" else "M24ai", p))
        for m in FLOWS + STOCK:
            row = dict(scenario=s, variant=v, policy=p, metric=m, y2045=a[m].loc[2045], y2055=a[m].loc[2055],
                       minimum=a[m].min(), maximum=a[m].max())
            if m in FLOWS:
                row["cumulative_2027_2055"] = a[m].sum()
            if onset and base is not None:
                row["minus_peace_2045"] = a[m].loc[2045] - base[m].loc[2045]
                row["minus_peace_2055"] = a[m].loc[2055] - base[m].loc[2055]
                if m in FLOWS:
                    row["minus_peace_cumulative"] = (a[m] - base[m]).sum()
                if m in PCT:
                    gap = a[m] / base[m] - 1
                    row.update(largest_shortfall_pct=gap.loc[onset:].min(), trough_year=int(gap.loc[onset:].idxmin()),
                               recovery_year=recovery_year(gap, onset))
            summary.append(row)
pd.DataFrame(summary).to_csv(OUT / "Data/Summary.csv", index=False, float_format="%.10g")

# change against the M24ai setting, and each component on its own
ch = []
for s, c, label, onset in CASES:
    for p in P:
        base = ANN[(s, "M24ai", p)]
        for v in ("K", "DIV_ONLY", "FUNDED_ONLY", "FZ", "PS075"):
            if (s, v, p) not in ANN:
                continue
            ref, against = (ANN[(s, "K", p)], "K") if v in ("FZ", "PS075") else (base, "M24ai")
            d = ANN[(s, v, p)] - ref
            row = dict(scenario=s, policy=p, variant=v, against=against)
            for m in ("real_gdp", "consumption_volume", "household_cash_income", "investment_real", "government_primary_expenditure"):
                row["cum_" + m] = d[m].sum()
            for m in ("government_debt", "capital_close", "nfc_loans", "household_deposit", "row_bond_outstanding"):
                row["y2055_" + m] = d[m].loc[2055]
            row["fin_cash_min"] = ANN[(s, v, p)].fin_sector_cash.min()
            row["fin_cash_min_against"] = ref.fin_sector_cash.min()
            ch.append(row)
pd.DataFrame(ch).to_csv(OUT / "Data/Change_vs_Reference.csv", index=False, float_format="%.10g")

gaps = []
for s, _, v, tags, _ in SCEN:
    if v not in ("K", "M24ai", "PS075") or "SQ" not in tags:
        continue
    for p in ("F", "N3"):
        d = ANN[(s, v, p)] - ANN[(s, v, "SQ")]
        for m in ("real_gdp", "consumption_volume", "household_cash_income", "government_debt"):
            gaps.append(dict(scenario=s, variant=v, policy=p, minus="SQ", metric=m, y2045=d[m].loc[2045], y2055=d[m].loc[2055],
                             cumulative=d[m].sum() if m != "government_debt" else None))
pd.DataFrame(gaps).to_csv(OUT / "Data/Policy_Gaps.csv", index=False, float_format="%.10g")

# recovery, funding, dividend and policy activation by year
rec, act, div = [], [], []
for s, _, v, tags, _ in SCEN:
    for p, t in tags.items():
        r, pt, cr = yr(t, "Risk_Events.csv"), yr(t, "Policy_Tax.csv"), yr(t, "Credit_Annual.csv")
        if r is not None and v in ("K", "FZ", "PS075", "FUNDED_ONLY") and "recovery_planned_repair" in r:
            x = r.reindex(IDX).drop(columns=["case"])
            # spend not executed, split into "not financed" (business funds) and "financed but not delivered" (rationing)
            price = x.capital_price
            x["spend_unfinanced_real"] = (x.private_recon_order_nominal - x.private_recon_financed_nominal) / price
            x["spend_undelivered_real"] = x.public_recon_funded_plan_real + x.private_recon_funded_plan_real \
                - x.public_recon_delivered_real - x.private_recon_delivered_real - x.spend_unfinanced_real
            # payment status of every capital invoice of the payer in that year (reconstruction is part of these invoices)
            inv = rd(t, "Trade_Invoices.csv")
            inv = inv[inv["item"].str.startswith("capex_purchase")]
            for name, payers in (("government", ["GOV"]), ("business", ["NFC", "FIN"])):
                g = inv[inv.payer.isin(payers)].groupby("year")[["cash", "credit"]].sum().reindex(IDX)
                x[f"{name}_capex_paid_cash"] = g.cash
                x[f"{name}_capex_unpaid"] = g.credit
            rec.append(x.assign(scenario=s, variant=v, policy=p))
        if v in ("K", "DIV_ONLY", "FZ", "PS075") and cr is not None and "fin_dividend_cash_limit" in cr:
            div.append(cr.reindex(IDX)[["fin_cash_before_dividend", "fin_dividend_rule_limit", "fin_dividend_cash_limit",
                                         "fin_dividend_cash_binding", "dividends_declared", "dividends_paid",
                                         "dividends_payable_close"]].assign(scenario=s, variant=v, policy=p))
        if v in ("K", "M24ai", "FZ"):
            z = pd.DataFrame(index=IDX)
            z["scenario"], z["variant"], z["policy"] = s, v, p
            z["vat_rate_standard"], z["vat_rate_food"] = col(pt, "rate_standard"), col(pt, "rate_food")
            z["n3_planned_rate"] = opt(pt, "n3_planned") if p == "N3" else float("nan")
            z["n3_review_reason"] = pt["n3_reason"].reindex(IDX) if p == "N3" else ""
            sr, sb = yr(t, "Surplus_Redemption_Annual.csv"), yr(t, "SS_Burden_Annual.csv")
            z["surplus_redemption"] = opt(sr, "paid")
            z["household_premium_relief"] = opt(sb, "relief")
            act.append(z)
for name, frames in (("Recovery_Annual", rec), ("Fin_Dividend_Annual", div), ("Policy_Activation", act)):
    pd.concat(frames).rename_axis("year").to_csv(OUT / f"Data/{name}.csv", float_format="%.10g")

# financial-sector cash, by year / item / counterparty / kind of contract (M24ai setting and new candidate)
fin = []
for s, v, p in [(s, v, p) for s, v, p in ANN if s in ("NK", "CP") and v in ("M24ai", "K")]:
    t = TAG[(s, v, p)]
    for name, kind in (("ledger.csv", "当年の請求・支払"), ("repayments.csv", "過年度の未払の支払")):
        x = rd(t, name)
        if x is None:
            continue
        amount = "paid" if "paid" in x else x.columns[-1]
        for side, sign, other in (("payee", 1., "payer"), ("payer", -1., "payee")):
            y = x[(x[side] == "FIN") & (x.year >= 2027)]
            if len(y):
                g = y.groupby(["year", "item", other], as_index=False)[amount].sum()
                g.columns = ["year", "item", "counterparty", "amount"]
                g["cash_in"] = sign * g.amount
                fin.append(g.assign(kind=kind, scenario=s, variant=v, policy=p)[
                    ["scenario", "variant", "policy", "year", "kind", "item", "counterparty", "cash_in"]])
    jn = rd(t, "accounting_journal.csv")
    jn = jn[(jn.sector == "FIN") & (jn.year >= 2027)]
    fin.append(pd.DataFrame(dict(scenario=s, variant=v, policy=p, year=jn.year, kind="金融取引（対外債の取得・利払等）",
                                 item="financing_net", counterparty="ROW/NFC", cash_in=jn.financing_net)))
F = pd.concat(fin)
F.to_csv(OUT / "Data/Fin_Cash_Decomposition.csv", index=False, float_format="%.10g")

# ---- constraint years ----
def years(mask):
    return ";".join(str(int(y)) for y in mask.index[mask]) if mask.any() else ""


rows = []
for (s, v, p), a in ANN.items():
    t = TAG[(s, v, p)]
    it, pt, r = rd(t, "Iterations.csv"), yr(t, "Policy_Tax.csv").reindex(IDX), yr(t, "Risk_Events.csv")
    rows.append(dict(scenario=s, variant=v, policy=p, supply_bound_years=int((a.capacity - a.real_gdp <= 1e-8).sum()),
                     government_unpaid_years=years(a.government_unpaid > 1e-8), fin_cash_negative_years=years(a.fin_sector_cash < -1e-8),
                     fin_cash_minimum=a.fin_sector_cash.min(), fin_dividend_unpaid_years=years(a.fin_dividend_unpaid > 1e-8),
                     recovery_unexecuted_years=years(opt(r, "recovery_unexecuted_repair") > 1e-9) if r is not None else "",
                     recovery_unexecuted_total=float(opt(r, "recovery_unexecuted_repair").sum()) if r is not None and "recovery_unexecuted_repair" in r else None,
                     n3_vat_below_plan_years=years(pt.rate_standard < pt.n3_planned - 1e-9) if p == "N3" else "",
                     max_iterations=int(it.iteration.max())))
pd.DataFrame(rows).to_csv(OUT / "Data/Constraint_Years.csv", index=False, float_format="%.10g")

# ---- strict runs (no ROW supplement) ----
strict = []
for s, c, label, onset in CASES:
    for p in P:
        t = f"S_{c}_{p}"
        text = (LOGS / f"{t}.log").read_text(errors="replace")
        errs = re.findall(r"^(\w*Error): (.*)$", text, re.M)
        complete = done(t)
        msg = "" if complete else (errs[-1][0] + ": " + errs[-1][1] if errs else "see log")
        hit = re.search(r"Limited STOP \(accepted value\)[^']*', (\d{4}), \('(\w+)', np\.float64\(([-0-9.e]+)\)", msg)
        row = dict(scenario=s, policy=p, result="COMPLETED_30Y" if complete else "STOP",
                   stop_year=int(hit.group(1)) if hit else None, sector=hit.group(2) if hit else "",
                   shortfall_trn=float(hit.group(3)) if hit else None, stop_message=msg)
        strict.append(row)
pd.DataFrame(strict).to_csv(OUT / "Data/Strict_Runs.csv", index=False)

# ---- checks ----
checks = []


def chk(i, name, value, ok):
    checks.append(dict(id=i, check=name, value=value, result="PASS" if ok else "FAIL"))


def hashes(tag):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (RUNS / ("X_" + tag)).glob("*.csv")}


def against(ref, ref_tag, tag):
    x = {f: h for f, h in zip(ref[ref.tag == ref_tag].file, ref[ref.tag == ref_tag].sha256) if "/" not in f}
    y = hashes(tag)
    return sum(x.get(f) != y.get(f) for f in set(x) | set(y)), len(x)


ah, ai = pd.read_csv(REFAH), pd.read_csv(REFAI)
for cid, label, pairs, ref in (
        ("C01", "平時・全切替OFFはM24ah固定出力と一致", [(f"AH_{p}", f"R_AI_{p}") for p in P], ah),
        ("C02", "平時・ROW補完のみはM24ah固定出力と一致", [(f"AH_{p}", f"R_PZ_{p}") for p in P], ah),
        ("C03", "M24ai構成12本はM24ai固定出力と一致", [(f"N_{c}_{p}", f"R_N_{c}_{p}") for _, c, _, _ in CASES for p in P], ai)):
    res = [against(ref, a, b) for a, b in pairs]
    bad, total = sum(r[0] for r in res), sum(r[1] for r in res)
    chk(cid, f"{label}（不一致ファイル数／{total}）", bad, bad == 0 and all(r[1] > 90 for r in res))
bad = []
for p in P:
    x, y = hashes(f"R_PZ_{p}"), hashes(f"KP_PZ_{p}")
    bad += [f for f in set(x) | set(y) if f != "Credit_Annual.csv" and x.get(f) != y.get(f)]
    a, b = rd(f"R_PZ_{p}", "Credit_Annual.csv"), rd(f"KP_PZ_{p}", "Credit_Annual.csv")
    if not a.equals(b[a.columns]):
        bad.append("Credit_Annual")
chk("C04", "平時は新スイッチONでも不変（Credit_Annualは追加列を除く。不一致数）", len(bad), not bad)

K = [(s, c, p) for s, c, _, _ in CASES for p in P]
m = min(ANN[(s, "K", p)].fin_sector_cash.min() for s, c, p in K)
chk("C05", "新候補：金融部門の預金は全12本・全年で負にならない（最小）", m, m >= -1e-8)
w = w2 = 0.
for s, c, p in K:
    cr = yr(f"K_{c}_{p}", "Credit_Annual.csv").reindex(range(2026, 2056))
    w = max(w, float((cr.dividends_paid - cr.dividend_limit).loc[2027:].max()))
    d = cr.dividends_payable_close.diff() - cr.dividends_declared + cr.dividends_paid
    w2 = max(w2, float(d.loc[2028:].abs().max()))
chk("C06", "配当の支払は上限以内（超過の最大）", w, w <= 1e-8)
chk("C07", "未払配当の残高増減＝配当決定−支払（差の最大。消滅させていない）", w2, w2 <= 1e-8)

KT = [f"K_{c}_{p}" for _, c, _, _ in CASES[1:] for p in P] + [f"V_PS_CP_{p}" for p in P] + [f"V_FZ_{c}_N3" for c in ("TW", "NA", "CP")]
a = b = c_ = d_ = e = 0.
for t in KT:
    r = yr(t, "Risk_Events.csv").reindex(IDX)
    a = max(a, float((r.recovery_backlog_close - r.recovery_backlog_open - r.applied_damage_real + r.recovery_actual_repair).abs().max()),
            float((r.recovery_backlog_open - r.recovery_backlog_close.shift()).abs().max()))
    b = max(b, float((r.applied_repair_real - r.recovery_actual_repair).abs().max()),
            float((r.recovery_actual_repair - r.recovery_planned_repair * r.funded_fraction).abs().max()))
    c_ = max(c_, float((r.private_recon_delivered_real - r.private_recon_financed_nominal / r.capital_price).max()),
             float((r.public_recon_delivered_real - r.public_recon_funded_plan_real).max()))
    share = r.funded_fraction * (r.public_recon_funded_plan_real + r.private_recon_funded_plan_real) \
        - r.public_recon_delivered_real - r.private_recon_delivered_real
    d_ = max(d_, float(share.abs().max()))
    e = min(e, float((r.recovery_planned_repair - r.recovery_actual_repair).min()))
chk("C08", "復旧残高の恒等式：期末＝期首＋毀損−実修復（差の最大）", a, a <= 1e-9)
chk("C09", "実修復＝予定×実行割合で、資本に入る修復と同じ（差の最大）", b, b <= 1e-9)
chk("C10", "実行量は発注・資金の範囲内（超過の最大）", c_, c_ <= 1e-8)
chk("C11", "実行割合＝（公費＋民間の実行量）÷予定（差の最大。1への丸めは1e-9以内のみ）", d_, d_ <= 1e-6)
chk("C12", "未実施分は負にならない（最小）", e, e >= -1e-9)

w = 0.
for s, c, _, _ in CASES:
    cols = ["event_multiplier", "background_factor", "applied_multiplier", "inflation_shock_pp", "damage_tw_real", "damage_nankai_real"]
    base = yr(f"K_{c}_SQ", "Risk_Events.csv")[cols]
    for p in ("F", "N3"):
        w = max(w, float((yr(f"K_{c}_{p}", "Risk_Events.csv")[cols] - base).abs().to_numpy().max()))
chk("C13", "共通ショックは3政策で同一（差の最大）", w, w == 0)

w = 0.
for s, c, _, _ in CASES:
    for p in P:
        e_, b0 = yr(f"K_{c}_{p}", "Kernel_ON_Annual.csv").reindex(IDX), yr(f"KP_PZ_{p}", "Kernel_ON_Annual.csv").reindex(IDX)
        pred = (e_.b10_disruption / b0.b10_disruption) * ((e_.b10_capital_open - e_.b10_damage) / (b0.b10_capital_open - b0.b10_damage)) ** .35 \
            * (e_.b10_labor_index / b0.b10_labor_index) ** .65 * (e_.b10_technology / b0.b10_technology)
        w = max(w, float((e_.b10_capacity / b0.b10_capacity / pred - 1).abs().max()))
chk("C14", "供給能力の平時比＝打撃係数×資本^0.35×労働^0.65（相対残差）", w, w <= 1e-12)
x = y = 0.
w = w2 = w3 = 0.
runs = sorted(set(TAG.values()))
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
chk("C15", f"各年の最終反復の残差（{len(runs)}本、許容1e-8）", x, x <= 1e-8)
chk("C16", "反復回数の最大（上限1800）", y, y <= 1800)
chk("C17", "債務増減＝発行−償還", w, w <= 1e-8)
chk("C18", "政府の現金恒等式・銀行の預金負債", w2, w2 <= 1e-8)
chk("C19", "国債の保有合計＝負債合計", w3, w3 <= 1e-8)
x = float(max((a_.real_gdp - a_.capacity).max() for a_ in ANN.values()))
chk("C20", "実質GDPは供給能力を超えない（超過の最大）", x, x <= 1e-8)
x = float(min(a_.government_deposit.min() for a_ in ANN.values()))
chk("C21", "政府預金は負にならない（最小）", x, x >= -1e-8)
# the new flows also match the ledger: FIN cash = previous + income/payments + financing
w = 0.
for t in runs:
    jn = rd(t, "accounting_journal.csv")
    jn = jn[jn.sector == "FIN"].set_index("year")
    ca = yr(t, "Cash_Annual.csv")
    d = ca.dep_FIN.diff() - (jn.cash_net + jn.repayment_net + jn.financing_net)
    w = max(w, float(d.loc[2028:].abs().max()))
chk("C22", "金融部門の現金増減＝収支＋過年度支払＋金融取引（差の最大）", w, w <= 1e-8)
# cash decomposition reproduces the same change
g = F.groupby(["scenario", "variant", "policy", "year"]).cash_in.sum()
w = 0.
for (s, v, p), grp in g.groupby(level=[0, 1, 2]):
    d = yr(TAG[(s, v, p)], "Cash_Annual.csv").dep_FIN.diff().loc[2028:]
    w = max(w, float((grp.droplevel([0, 1, 2]).reindex(d.index) - d).abs().max()))
chk("C23", "金融部門の内訳の合計＝現金増減（差の最大）", w, w <= 1e-6)
bad = [t for t in runs if t.startswith("V_FZ") and not t.endswith("N3")]
chk("C24", "N3の凍結感度はN3にのみ適用（他政策の実行数）", len(bad), not bad)
w = 0
for t in [f"V_FZ_{c}_N3" for c in ("TW", "NA", "CP")]:
    pt, r = yr(t, "Policy_Tax.csv").reindex(IDX), yr(t, "Risk_Events.csv").reindex(IDX)
    rise = pt.rate_standard.diff() > 1e-9
    w += int((rise & (r.recovery_backlog_open > 1e-9)).sum())
chk("C25", "凍結感度では復旧残高がある年に税率を引き上げない（違反年数）", w, w == 0)
pd.DataFrame(checks).to_csv(OUT / "Results/Checks.csv", index=False, float_format="%.10g")

pd.DataFrame([dict(tag=d.name[2:], file=f.name, bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
              for d in sorted(RUNS.glob("X_*")) if d.name[2:].split("_")[0] in ("K", "KP", "R", "V", "DD", "DR", "S")
              and done(d.name[2:]) for f in sorted(d.glob("*.csv"))]).to_csv(OUT / "Results/Raw_Run_Hashes.csv", index=False)
print(pd.DataFrame(checks).to_string(index=False))
print(pd.DataFrame(strict).to_string(index=False))
