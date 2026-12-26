#!/usr/bin/env python3
"""M24ai analysis.  usage: python3 -I -B analyze_ai.py RUNS_DIR OUT_DIR M24AH_HASHES_CSV LOGS_DIR
RUNS_DIR holds X_<tag>/ (final M24ai runs).  LOGS_DIR holds <tag>.log (Execution.log of the Z_ strict runs).
Writes OUT_DIR/{Data,Results}.  Every number comes from run outputs; a stopped run has no values (never zero-filled)."""
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RUNS, OUT, REFH, LOGS = (Path(a) for a in sys.argv[1:5])
(OUT / "Data").mkdir(parents=True, exist_ok=True)
(OUT / "Results").mkdir(parents=True, exist_ok=True)
POLICIES = ("SQ", "F", "N3")
IDX = pd.RangeIndex(2027, 2056)
# scenario: (label, {policy: tag}, first event year, group)
SCEN = {
    "NONE": ("平時（イベントなし）", {p: f"PZ_{p}" for p in POLICIES}, None, "main"),
    "BG": ("背景ショック", {p: f"N_BG_{p}" for p in POLICIES}, 2028, "main"),
    "TW": ("台湾有事2027", {p: f"N_TW_{p}" for p in POLICIES}, 2027, "main"),
    "NK": ("南海トラフ2031", {p: f"N_NA_{p}" for p in POLICIES}, 2031, "main"),
    "CP": ("複合（台湾＋南海）", {p: f"N_CP_{p}" for p in POLICIES}, 2027, "main"),
    "TWQ": ("台湾・投資価格未接続", {p: f"M_TW_{p}" for p in POLICIES}, 2027, "sens"),
    "CPQ": ("複合・投資価格未接続", {p: f"M_CP_{p}" for p in POLICIES}, 2027, "sens"),
    "CPX": ("複合・復旧公費なし", {p: f"Nx_CP_{p}" for p in POLICIES}, 2027, "sens"),
    "CPFZ": ("複合・N3消費税の危機凍結", {"N3": "Nfz_CP_N3"}, 2027, "sens"),
}


def rd(tag, name):
    p = RUNS / ("X_" + tag) / name
    return pd.read_csv(p) if p.exists() else None


def yr(tag, name):
    d = rd(tag, name)
    return None if d is None or not len(d) else d.set_index("year")


def col(d, n):
    if d is None or n not in d:
        raise KeyError(n)
    s = d[n].reindex(IDX)
    if s.isna().any():
        raise ValueError(("missing years", n))
    return s


def annual(tag):
    k, v = yr(tag, "Kernel_ON_Annual.csv"), yr(tag, "Volume_Measure_Annual.csv")
    fs = rd(tag, "Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
    cash, pt = yr(tag, "Cash_Annual.csv"), yr(tag, "Policy_Tax.csv")
    gc = rd(tag, "Native_Government_Cash.csv")
    gc = gc[gc.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year")
    kf = rd(tag, "Kernel_ON_Fiscal.csv")
    scopes = {s: kf[kf.scope == s].set_index("year") for s in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")}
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
    a["tax_total"] = sum(col(fs, n) for n in ("income_tax", "consumption_tax", "corporate_tax", "other_tax"))
    a["social_contributions"] = col(fs, "social_contributions")
    a["government_debt"] = col(k, "gg_debt")
    a["government_deposit"] = col(gc, "deposits_close")
    a["government_net_debt"] = a.government_debt - a.government_deposit
    a["government_unpaid"] = col(gc, "payables_close")
    a["government_bond_issuance"] = sum(col(scopes[s], "net_issuance") for s in scopes)
    a["government_interest"] = sum(col(scopes[s], "interest_paid") for s in scopes)
    a["row_unpaid"] = col(cash, "pay_ROW")
    a["unpaid_all_sectors"] = col(cash, "payables_close")
    a["investment_real"] = col(k, "formation_real")
    a["capital_close"] = col(k, "capital_close")
    a["firm_investment_nominal"] = col(k, "I_firm")
    a["government_investment_nominal"] = col(k, "I_gg")
    a["employed_persons"] = col(k, "labor")
    a["unrealised_household_demand"] = col(k, "RAT_unrealised_C_hh")
    a["fin_sector_cash"] = col(cash, "dep_FIN")
    a["vat_rate_standard"] = col(pt, "rate_standard")
    a["price_factor"] = col(pt, "price_factor")
    return a


ANN = {(s, p): annual(t) for s, (_, tags, _, _) in SCEN.items() for p, t in tags.items()}
A = pd.concat([a.assign(scenario=s, policy=p) for (s, p), a in ANN.items()])
A = A[["scenario", "policy"] + [c for c in A.columns if c not in ("scenario", "policy")]]
A.to_csv(OUT / "Data/Annual_Comparison.csv", float_format="%.10g")

# ---- event effects against no-event and against background ----
PCT = ["real_gdp", "nominal_gdp", "capacity", "consumption_volume", "household_cash_income", "household_cash_income_real",
       "investment_real", "capital_close"]
LEVEL = ["tax_total", "social_contributions", "government_debt", "government_net_debt", "government_unpaid", "row_unpaid",
         "household_deposit", "fin_sector_cash", "employed_persons"]
FLOWS = ["real_gdp", "nominal_gdp", "consumption_volume", "consumption_nominal", "household_cash_income", "investment_real",
         "tax_total", "social_contributions"]
THRESH = .005


def recovery(gap, onset):
    """(largest shortfall, its year, first year from which the shortfall stays within 0.5% through 2055)."""
    g = gap.loc[onset:]
    if g.min() >= -THRESH:
        return g.min(), int(g.idxmin()), "下落が0.5%以内"
    trough = int(g.idxmin())
    for y in range(trough + 1, 2056):
        if (g.loc[y:] >= -THRESH).all():
            return g.min(), trough, str(y)
    return g.min(), trough, "未回復"


effects, cumulative = [], []
for (s, p), a in ANN.items():
    if s == "NONE":
        continue
    onset = SCEN[s][2]
    for ref in ("NONE", "BG"):
        if s == ref or (s == "BG" and ref == "BG"):
            continue
        b = ANN[(ref, p)]
        for m in PCT:
            gap = a[m] / b[m] - 1
            low, ly, rec = recovery(gap, onset)
            effects.append(dict(scenario=s, policy=p, versus=ref, metric=m, kind="pct", largest_shortfall=low, trough_year=ly,
                                recovery_year=rec, gap_2035=gap.loc[2035], gap_2045=gap.loc[2045], gap_2055=gap.loc[2055]))
        for m in LEVEL:
            d = a[m] - b[m]
            effects.append(dict(scenario=s, policy=p, versus=ref, metric=m, kind="level", largest_shortfall=d.min(),
                                trough_year=int(d.idxmin()), recovery_year="", gap_2035=d.loc[2035], gap_2045=d.loc[2045],
                                gap_2055=d.loc[2055]))
        for m in FLOWS:
            d = a[m] - b[m]
            cumulative.append(dict(scenario=s, policy=p, versus=ref, metric=m, cumulative_2027_2055=d.sum(),
                                   cumulative_shortfall_years_only=d.clip(upper=0).sum(),
                                   percent_of_reference=d.sum() / b[m].sum()))
pd.DataFrame(effects).to_csv(OUT / "Data/Event_Effects.csv", index=False, float_format="%.10g")
pd.DataFrame(cumulative).to_csv(OUT / "Data/Cumulative_Loss.csv", index=False, float_format="%.10g")

# ---- policy gaps inside each scenario ----
GAP = ["real_gdp", "consumption_volume", "household_cash_income", "government_debt", "government_unpaid", "household_deposit", "row_unpaid"]
gaps = []
for s in SCEN:
    if (s, "SQ") not in ANN:
        continue
    for p in ("F", "N3"):
        d = ANN[(s, p)][GAP] - ANN[(s, "SQ")][GAP]
        for period, row in (("2035", d.loc[2035]), ("2045", d.loc[2045]), ("2055", d.loc[2055]), ("cum2027_2055", d.sum())):
            if period.startswith("cum"):
                row = row[["real_gdp", "consumption_volume", "household_cash_income"]]
            gaps.append(dict(scenario=s, policy=p, minus="SQ", period=period, **row.to_dict()))
pd.DataFrame(gaps).to_csv(OUT / "Data/Policy_Gaps.csv", index=False, float_format="%.10g")

# ---- activation ledger (planned schedule vs what each native year used; policy responses) ----
ledger = []
for (s, p), _ in ANN.items():
    tag = SCEN[s][1][p]
    pt, sb, sr = yr(tag, "Policy_Tax.csv"), yr(tag, "SS_Burden_Annual.csv"), yr(tag, "Surplus_Redemption_Annual.csv")
    r = yr(tag, "Risk_Events.csv")
    z = pd.DataFrame(index=IDX)
    z.index.name = "year"
    z["scenario"], z["policy"] = s, p
    if r is not None:
        z = z.join(r.drop(columns=["case"]))
    z["vat_rate_standard"] = col(pt, "rate_standard")
    z["vat_rate_food"] = col(pt, "rate_food")
    z["n3_vat_review_reason"] = pt["n3_reason"].reindex(IDX) if p == "N3" else ""
    z["n3_vat_planned_rate"] = pt["n3_planned"].reindex(IDX) if p == "N3" else np.nan
    z["household_premium_relief"] = sb["relief"].reindex(IDX)
    z["surplus_redemption"] = sr["paid"].reindex(IDX)
    ledger.append(z)
pd.concat(ledger).to_csv(OUT / "Data/Activation_Ledger.csv", float_format="%.10g")

# ---- constraint years ----


def years(mask):
    return ";".join(str(int(y)) for y in mask.index[mask]) if mask.any() else ""


rows = []
for (s, p), a in ANN.items():
    tag = SCEN[s][1][p]
    it = rd(tag, "Iterations.csv")
    pt = yr(tag, "Policy_Tax.csv").reindex(IDX)
    demand = a.capacity - a.real_gdp > 1e-8
    rows.append(dict(scenario=s, policy=p, supply_bound_years=int((~demand).sum()), demand_bound_years=years(demand),
                     government_unpaid_years=years(a.government_unpaid > 1e-8), fin_cash_negative_years=years(a.fin_sector_cash < -1e-8),
                     fin_cash_minimum=a.fin_sector_cash.min(), row_unpaid_2055=a.row_unpaid.loc[2055],
                     n3_vat_below_plan_years=years(pt.rate_standard < pt.n3_planned - 1e-9) if p == "N3" else "",
                     max_iterations=int(it.iteration.max())))
pd.DataFrame(rows).to_csv(OUT / "Data/Constraint_Years.csv", index=False, float_format="%.10g")

# ---- strict runs (no supplement): where they stop ----
strict = []
for s, code in (("BG", "BG"), ("TW", "TW"), ("NK", "NA"), ("CP", "CP")):
    for p in POLICIES:
        text = (LOGS / f"Y_{code}_{p}.log").read_text(errors="replace")
        done = [int(x) for x in re.findall(r"ROW converged on trial (\d{4})", text)]
        err = re.search(r"^ValueError: \('(ROW acquisition[^']*)', '(\w+)', np.float64\(([-0-9.e]+)\)\)", text, re.M)
        complete = rd(f"Y_{code}_{p}", "Kernel_ON_Annual.csv") is not None
        strict.append(dict(scenario=s, policy=p, result="COMPLETED_30Y" if complete else "STOP",
                           last_accepted_year=max(done), stop_year="" if complete else max(done) + 1,
                           reason="" if complete else err.group(1), sector="" if complete else err.group(2),
                           shortfall_trn="" if complete else float(err.group(3))))
        w = yr(f"N_{code}_{p}", "Risk_Events.csv").row_fin_purchase_withheld.fillna(0.)
        hit = w[w > 1e-9]
        strict[-1]["accepted_withholding_years"] = ";".join(str(y) for y in hit.index) or "なし"
        strict[-1]["accepted_withholding_trn"] = float(hit.sum())
pd.DataFrame(strict).to_csv(OUT / "Data/Strict_Runs.csv", index=False, float_format="%.10g")

# ---- checks ----
checks = []


def chk(i, name, value, ok):
    checks.append(dict(id=i, check=name, value=value, result="PASS" if ok else "FAIL"))


def hashes(tag):
    d = RUNS / ("X_" + tag)
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in d.glob("*.csv")}


ref = pd.read_csv(REFH)
for i, (prefix, label) in enumerate((("AI", "全切替OFF"), ("PZ", "金融部門の補完のみON")), 1):
    bad = total = 0
    for p in POLICIES:
        x = {f: h for f, h in zip(ref[ref.tag == "AH_" + p].file, ref[ref.tag == "AH_" + p].sha256) if "/" not in f}
        y = hashes(f"{prefix}_{p}")
        bad += sum(x.get(f) != y.get(f) for f in set(x) | set(y))
        total += len(x)
    chk(f"C0{i}", f"平時（{label}）はM24ah固定出力と一致（不一致ファイル数／{total}）", bad, bad == 0 and total == 309)
bad, n = [], 0
for r in strict:
    if r["result"] != "COMPLETED_30Y":
        continue
    s, p = {"NK": "NA"}.get(r["scenario"], r["scenario"]), r["policy"]
    x, y = hashes(f"Y_{s}_{p}"), hashes(f"N_{s}_{p}")
    bad += [f"{s}_{p}:{f}" for f in set(x) | set(y) if f != "Risk_Events.csv" and x.get(f) != y.get(f)]
    a = rd(f"Y_{s}_{p}", "Risk_Events.csv").drop(columns="row_fin_purchase_withheld")
    b = rd(f"N_{s}_{p}", "Risk_Events.csv")
    if not a.equals(b.drop(columns="row_fin_purchase_withheld")) or b.row_fin_purchase_withheld.abs().max() > 0:
        bad.append(f"{s}_{p}:Risk_Events")
    n += 1
chk("C03", f"補完なしで完走する{n}ケースは、補完ONでも結果が一致（不一致数。記録列1列を除く）", len(bad), not bad and n == 5)

ev = [(s, p) for s, p in ANN if s != "NONE"]
w = 0.
for s, p in ev:
    e, b = yr(SCEN[s][1][p], "Kernel_ON_Annual.csv").reindex(IDX), yr(SCEN["NONE"][1][p], "Kernel_ON_Annual.csv").reindex(IDX)
    pred = (e.b10_disruption / b.b10_disruption) * ((e.b10_capital_open - e.b10_damage) / (b.b10_capital_open - b.b10_damage)) ** .35 \
        * (e.b10_labor_index / b.b10_labor_index) ** .65 * (e.b10_technology / b.b10_technology)
    w = max(w, float((e.b10_capacity / b.b10_capacity / pred - 1).abs().max()))
chk("C04", "供給能力の平時比＝打撃係数×資本^0.35×労働^0.65（伝播の照合、相対残差）", w, w <= 1e-12)

# the definitions, rebuilt here from the fixed numbers, independently of the engine's schedule code
w = 0.
for s, p in ev:
    r = yr(SCEN[s][1][p], "Risk_Events.csv")
    for y in IDX:
        bg = (.99 if y >= 2029 and (y - 2029) % 3 == 0 else 1.) * (.995 if y >= 2028 and (y - 2028) % 2 == 0 else 1.)
        ev_m = 1.
        if s in ("TW", "CP", "CPX", "CPFZ", "TWQ", "CPQ") and 2027 <= y < 2032:
            ev_m *= 1 - .05 * (1 - (y - 2027) / 5) * .70
        if s in ("NK", "CP", "CPX", "CPFZ", "CPQ") and 2031 <= y < 2051:
            ev_m *= 1 - .10 * (1 - (y - 2031) / 20) * .55
        w = max(w, abs(r.applied_multiplier[y] - ev_m * bg),
                abs(r.inflation_shock_pp[y] - (.05 if y == 2027 and s in ("TW", "CP", "CPX", "CPFZ", "TWQ", "CPQ") else 0.)))
chk("C05", "毎年の適用係数・物価ショック＝固定定義から作り直した値", w, w <= 1e-12)
w = 0.
for s, p in ev:
    r = yr(SCEN[s][1][p], "Risk_Events.csv")
    w = max(w, float((r.applied_damage_real - r.damage_tw_real - r.damage_nankai_real).abs().max()),
            float((r.applied_repair_real - r.repair_real).abs().max()))
chk("C06", "資本の毀損・修復は予定どおり適用（差の最大）", w, w <= 1e-9)
w = 0.
for s in SCEN:
    ps = [p for p in POLICIES if (s, p) in ANN]
    if s == "NONE" or len(ps) < 2:
        continue
    cols = ["event_multiplier", "background_factor", "applied_multiplier", "inflation_shock_pp", "damage_tw_real",
            "damage_nankai_real", "repair_real", "public_recon_planned_real", "private_recon_planned_real"]
    base = yr(SCEN[s][1][ps[0]], "Risk_Events.csv")[cols]
    for p in ps[1:]:
        w = max(w, float((yr(SCEN[s][1][p], "Risk_Events.csv")[cols] - base).abs().to_numpy().max()))
chk("C07", "共通ショックは3政策で同一（差の最大）", w, w == 0)
w = 0.
for p in POLICIES:
    ratio = yr(SCEN["TW"][1][p], "Policy_Tax.csv").price_factor / yr(SCEN["NONE"][1][p], "Policy_Tax.csv").price_factor
    w = max(w, abs(float(ratio[2027]) - 1.05))
chk("C08_first", "（当初の式・事後に不適切と判明：price_factorは消費税の係数で、物価ショックを含まない）台湾2027年の価格係数は平時の1.05倍（差）", w, w <= 1e-9)
w = 0.
for p in POLICIES:
    e, b = yr(SCEN["TW"][1][p], "Kernel_ON_Annual.csv").defl, yr(SCEN["NONE"][1][p], "Kernel_ON_Annual.csv").defl
    w = max(w, abs(float((e[2027] - b[2027]) / b[2026]) - .05))
chk("C08", "台湾2027年の物価の上乗せ＝前年水準の5ポイント（事後に定式化、差の最大）", w, w <= 1e-12)
x = y = 0.
for (s, p) in ANN:
    t = SCEN[s][1][p]
    it = rd(t, "Iterations.csv")
    x = max(x, float(it.groupby("year").tail(1)[["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual"]].abs().max().max()))
    y = max(y, int(it.iteration.max()))
chk("C09", "各年の最終反復の残差（許容1e-8）", x, x <= 1e-8)
chk("C10", "反復回数の最大（上限1800）", y, y <= 1800)
w = w2 = w3 = 0.
for (s, p) in ANN:
    t = SCEN[s][1][p]
    kf = rd(t, "Kernel_ON_Fiscal.csv")
    w = max(w, float(((kf.debt_close - kf.debt_open) - (kf.net_issuance - kf.net_redemption)).abs().max()))
    g = rd(t, "Native_Government_Cash.csv")
    w2 = max(w2, float(g.cash_identity.abs().max()), float(g.fin_deposit_counterparty_residual.abs().max()))
    b = rd(t, "Balance_Sheets.csv")
    b = b[b.instrument == "BOND"].groupby("year")[["close_asset", "close_liability"]].sum()
    w3 = max(w3, float((b.close_asset - b.close_liability).abs().max()))
chk("C11", "債務増減＝発行−償還", w, w <= 1e-8)
chk("C12", "政府の現金恒等式・銀行の預金負債", w2, w2 <= 1e-8)
chk("C13", "国債の保有合計＝負債合計", w3, w3 <= 1e-8)
x = float(max((a.real_gdp - a.capacity).max() for a in ANN.values()))
chk("C14", "実質GDPは供給能力を超えない（超過の最大）", x, x <= 1e-8)
x = float(min(a.government_deposit.min() for a in ANN.values()))
chk("C15", "政府預金は負にならない（最小）", x, x >= -1e-8)
w = 0
for s, p in ANN:
    if s == "NONE":
        continue
    r = yr(SCEN[s][1][p], "Risk_Events.csv")
    held = r.row_fin_purchase_withheld.fillna(0) > 1e-9
    w += int((held & ~(ANN[(s, p)].fin_sector_cash < -1e-8)).sum())
chk("C16_first", "（当初の式・事後に不適切と判明：抑制で現金がちょうど0になる年を違反に数えた）購入抑制は現金がマイナスの年だけ（違反年数）", w, w == 0)
w = 0
for s, p in ANN:
    if s == "NONE":
        continue
    r = yr(SCEN[s][1][p], "Risk_Events.csv")
    held = r.row_fin_purchase_withheld.fillna(0) > 1e-9
    w += int((held & (ANN[(s, p)].fin_sector_cash > 1e-8)).sum())
chk("C16", "購入抑制は、年末の現金が残らない年にだけ働く（事後に定式化、違反年数）", w, w == 0)
x = max(float((ANN[(s, p)].employed_persons - ANN[("NONE", p)].employed_persons).abs().max()) for s, p in ev)
chk("C17", "就業者数はイベントで変わらない（固定定義に経路がないことの確認、人）", x, x == 0)
bad = []
for s in ("BG", "NA"):
    for p in POLICIES:
        x, y = hashes(f"M_{s}_{p}"), hashes(f"N_{s}_{p}")
        bad += [f for f in set(x) | set(y) if x.get(f) != y.get(f)]
chk("C18", "物価ショックのない背景・南海は、投資価格の接続で全CSVが変わらない（不一致数）", len(bad), not bad)
w = 0.
for s in ("TW", "CP", "CPX", "CPFZ"):
    for p in SCEN[s][1]:
        e, b = yr(SCEN[s][1][p], "Kernel_ON_Annual.csv"), yr(SCEN["NONE"][1][p], "Kernel_ON_Annual.csv")
        dom = yr(SCEN["NONE"][1][p], "Kernel_ON_Annual.csv").defl
        ratio = e.capital_price / b.capital_price
        w = max(w, float((ratio.loc[2027:] - ratio[2027]).abs().max()),
                abs(float(ratio[2027]) - float((e.defl[2027]) / (dom[2027]))))
chk("C19", "資本財の価格の平時比＝2027年の直接の物価ショック分で、以後一定（差の最大）", w, w <= 1e-9)
pd.DataFrame(checks).to_csv(OUT / "Results/Checks.csv", index=False, float_format="%.10g")
print(pd.DataFrame(checks).to_string(index=False))

raw = []
tags = sorted({t for _, ts, _, _ in SCEN.values() for t in ts.values()}
              | {f"AI_{p}" for p in POLICIES} | {f"{k}_{s}_{p}" for k in ("Y", "Z") for s in ("BG", "TW", "NA", "CP") for p in POLICIES}
              | {f"M_{s}_{p}" for s in ("BG", "NA") for p in POLICIES} | {f"Mx_CP_{p}" for p in POLICIES} | {"Mfz_CP_N3"})
for t in tags:
    for f, h in sorted(hashes(t).items()):
        raw.append(dict(tag=t, file=f, bytes=(RUNS / ("X_" + t) / f).stat().st_size, sha256=h))
pd.DataFrame(raw).to_csv(OUT / "Results/Raw_Run_Hashes.csv", index=False)
print("raw hashes", len(raw), "runs", len({r['tag'] for r in raw}))
