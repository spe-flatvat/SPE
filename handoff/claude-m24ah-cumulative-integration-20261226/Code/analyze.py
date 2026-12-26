#!/usr/bin/env python3
"""M24ah analysis. usage: python3 -I -B analyze.py RUNS_DIR OUT_DIR M24_HASHES_CSV
RUNS_DIR has X_<tag>/ (M24ah AH_*, references AE_S*V and AF_*, AG_RN1).  Writes OUT_DIR/{Data,Results}."""
import sys, hashlib, json
from pathlib import Path
import numpy as np, pandas as pd

RUNS, OUT, REFH = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
(OUT / "Data").mkdir(parents=True, exist_ok=True); (OUT / "Results").mkdir(parents=True, exist_ok=True)
CASES = {  # case: (tag, policy, label, group)
 "SQ": ("AH_SQ","SQ","統合SQ","main"), "F": ("AH_F","F","統合F","main"), "N3": ("AH_N3","N3","統合N3","main"),
 "SQ_NR": ("AH_OFFSQ","SQ","償還なし","noredeem"), "F_NR": ("AH_OFFF","F","償還なし","noredeem"), "N3_NR": ("AH_N3_NR","N3","償還なし","noredeem"),
 "N3_M3": ("AH_N3_M3","N3","手元資金3か月","sens"), "N3_CST": ("AH_N3_CST","N3","法人14.66%","sens"),
 "N3_C20": ("AH_N3_C20","N3","法人実効20%","sens"), "N3_HALF": ("AH_N3_H","N3","所得課税の適用50%","sens"),
 "N3_NOINC": ("AH_N3_NI","N3","混合所得・配当なし","sens"),
 "SQ_EF": ("AH_SQ_EF","SQ","事業主負担は企業","sens"), "F_EF": ("AH_F_EF","F","事業主負担は企業","sens"), "N3_EF": ("AH_N3_EF","N3","事業主負担は企業","sens"),
 "SQ_GRW": ("AH_SQ_GRW","SQ","13.8兆=GRW","sens"), "F_GRW": ("AH_F_GRW","F","13.8兆=GRW","sens"), "N3_GRW": ("AH_N3_GRW","N3","13.8兆=GRW","sens"),
 "SQ_AE": ("AE_SQV","SQ","M24ae (修正前)","version"), "F_AE": ("AE_SFV","F","M24ae (修正前)","version"), "N3_AE": ("AE_SNV","N3","M24ae (修正前)","version"),
 "SQ_AF": ("AF_CQ","SQ","M24af (非課税分離)","version"), "F_AF": ("AF_CF","F","M24af (広基化)","version"), "N3_AF": ("AF_CNI","N3","M24af (所得課税)","version"),
 "N3_AG": ("AG_RN1","N3","M24ag (償還M1)","version")}
idx = pd.RangeIndex(2027, 2056)
ANN, ACT = {}, {}
def rd(tag, name):
    p = RUNS / ("X_" + tag) / name
    return pd.read_csv(p) if p.exists() else None
def yr(tag, name):
    d = rd(tag, name)
    return None if d is None or not len(d) else d.set_index("year")
def col(d, n, idx, default=0.0):
    if d is None or n not in d: return pd.Series(default, index=idx)
    return d[n].reindex(idx).fillna(default)

idx = pd.RangeIndex(2027, 2056)
ANN, ACT = {}, {}
for c, (t, pol, lab, grp) in CASES.items():
    k, v = yr(t, "Kernel_ON_Annual.csv"), yr(t, "Volume_Measure_Annual.csv")
    fs = rd(t, "Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
    cash, cr = yr(t, "Cash_Annual.csv"), yr(t, "Credit_Annual.csv")
    kf = rd(t, "Kernel_ON_Fiscal.csv"); kf = kf[kf.scope == "GENERAL_GOVERNMENT"].set_index("year") if "GENERAL_GOVERNMENT" in set(kf.scope) else kf.groupby("year").sum(numeric_only=True)
    pub = rd(t, "Public_SS_Annual.csv").groupby("year")[["cash_benefits_accrued", "in_kind_accrued"]].sum()
    reb = yr(t, "Rebate_Ledger.csv")
    a = pd.DataFrame(index=idx); a.index.name = "year"
    a.insert(0, "case", c)
    a["nominal_gdp"] = col(v, "gdp_nominal", idx); a["real_gdp_constant_price"] = col(v, "real_gdp_constant_price", idx)
    a["household_consumption_nominal"] = col(v, "market_consumption_nominal", idx); a["household_consumption_volume"] = col(v, "market_volume_constant_price", idx)
    a["household_cash_disposable"] = col(k, "HH_disposable", idx)
    for n in ("income_tax", "consumption_tax", "corporate_tax", "other_tax", "social_contributions"):
        a[n + "_accrued"] = col(fs, n, idx)
    a["social_cash_benefits"] = col(pub, "cash_benefits_accrued", idx); a["social_in_kind_benefits"] = col(pub, "in_kind_accrued", idx)
    a["government_transfer_to_social_security"] = col(fs, "transfer_in", idx)
    a["rebate_paid"] = col(reb, "paid", idx)
    a["government_bond_net_issuance"] = col(kf, "net_issuance", idx); a["government_bond_redemption"] = col(kf, "net_redemption", idx)
    a["government_uncovered_need"] = col(kf, "uncovered_need", idx); a["government_debt"] = col(k, "gg_debt", idx)
    a["employed_persons"] = col(k, "labor", idx); a["capital_close"] = col(k, "capital_close", idx)
    a["capacity"] = col(k, "capacity", idx); a["formation_real"] = col(k, "formation_real", idx)
    a["firm_investment_nominal"] = col(k, "I_firm", idx)
    a["unpaid_claims_close_all_sectors"] = col(cash, "payables_close", idx); a["new_unpaid_all_sectors"] = col(cash, "new_unpaid", idx)
    a["government_deposit_end"] = col(cash, "dep_GOV", idx); a["row_unpaid_payable_close"] = col(cash, "pay_ROW", idx)
    a["nfc_deposit_end"] = col(k, "DEP_NFC", idx); a["household_deposit_end"] = col(k, "DEP_HH", idx)
    a["nfc_credit_approved"] = col(cr, "approved_nfc", idx); a["credit_rejected"] = col(cr, "rejected", idx)
    a["row_payable"] = col(k, "AP_ROW", idx); a["row_deposit_end"] = col(k, "DEP_ROW", idx)
    a["unrealised_household_demand"] = col(k, "RAT_unrealised_C_hh", idx)
    gc = rd(t, "Native_Government_Cash.csv"); gc = gc[gc.account=="GOV_CENTRAL_LOCAL_POOL"].set_index("year")
    kfa = rd(t, "Kernel_ON_Fiscal.csv"); sc = {s: kfa[kfa.scope==s].set_index("year") for s in ("CENTRAL","LOCAL","SOCIAL_SECURITY")}
    sr = yr(t, "Surplus_Redemption_Annual.csv")
    for n, s in (("bond_new_issuance","net_issuance"),("bond_redemption","net_redemption"),("interest_paid_government","interest_paid")):
        a[n] = sum(col(sc[x], s, idx) for x in sc)
    a["government_bond_redemption"] = a.bond_redemption; a["government_bond_net_issuance"] = a.bond_new_issuance
    a["government_deposit_end"] = col(gc, "deposits_close", idx); a["government_unpaid_end"] = col(gc, "payables_close", idx)
    a["government_debt_general"] = col(kf, "debt_close", idx) if "debt_close" in kf else col(k, "gg_debt", idx)
    a["government_net_debt_of_deposit"] = a.government_debt - a.government_deposit_end
    a["government_cash_receipts"] = col(gc, "current_receipts", idx); a["government_cash_disbursements"] = col(gc, "current_disbursements", idx)
    a["new_unpaid_and_iterations_year"] = col(cash, "iterations", idx)
    a = a.drop(columns=["government_debt_general","new_unpaid_and_iterations_year"]); a["iterations"] = col(cash,"iterations",idx)
    ANN[c] = a

    # ---- activation ledger (policy-specific mechanisms; 0 = not activated) ----
    pt, sb, sp = yr(t, "Policy_Tax.csv"), yr(t, "SS_Burden_Annual.csv"), yr(t, "SS_Policy_Annual.csv")
    pit, cb, corp = yr(t, "Personal_Tax.csv"), rd(t, "Common_Base_Annual.csv"), rd(t, "Corporate_Tax_Diagnostic.csv")
    z = pd.DataFrame(index=idx); z.index.name = "year"
    z.insert(0, "case", c); z.insert(1, "policy", pol)
    z["surplus_redemption"] = col(sr, "paid", idx); z["redemption_holder_cap_binds"] = col(sr, "holder_cap_binds", idx)*1.0
    z["N3_base_mixed_income"] = col(pit, "ext_mixed_income", idx); z["N3_base_dividends"] = col(pit, "ext_dividends", idx)
    z["vat_rate_standard"] = col(pt, "rate_standard", idx); z["vat_rate_food"] = col(pt, "rate_food", idx)
    z["n3_vat_review_reason"] = col(pt, "n3_reason", idx, "")
    z["consumer_price_factor"] = col(pt, "price_factor", idx)
    z["F_medical_broadening_output_tax"] = col(pt, "medical_output_vat", idx); z["F_medical_input_credit"] = col(pt, "medical_input_credit", idx)
    z["F_medical_net_payable"] = col(pt, "medical_credit_net_payable", idx)
    for cls in ("EDU", "RENT", "FIN"):
        s = None if cb is None else cb[cb.cls == cls].set_index("year")
        z[f"exempt_{cls}_base_separated"] = col(s, "base", idx)
        z[f"exempt_{cls}_tax_removed_at_policy_rate"] = col(s, "removed_tax", idx)
        z[f"exempt_{cls}_tax_held_at_SQ_rate"] = col(s, "moved_to_remainder", idx)
        z[f"F_broadening_{cls}_net_payable"] = col(s, "net_payable", idx)
    z["household_premium_relief"] = col(sb, "relief", idx)
    z["net_treasury_change_relief_minus_copay_return"] = sum(col(sb, "treasury_change_" + s, idx) for s in ("PEN", "MED", "LTC", "OTH"))
    z["patient_effective_share"] = col(sb, "patient_share", idx)
    z["patient_extra_paid_by_household"] = col(sb, "patient_extra", idx)
    z["copay_public_return_to_treasury"] = col(sb, "copay_public_return", idx); z["copay_premium_return_to_payers"] = col(sb, "copay_premium_return", idx)
    z["pension_recipient_ratio"] = col(sp, "recipient_ratio", idx, 1.0)
    z["pension_benefit_after"] = col(sp, "pension_after", idx)
    z["N3_income_tax_WAGE"] = col(pit, "n3_WAGE", idx); z["N3_income_tax_BUSINESS"] = col(pit, "n3_BUSINESS", idx); z["N3_income_tax_FIN"] = col(pit, "n3_FIN", idx)
    z["existing_income_tax_displaced"] = col(pit, "displaced", idx); z["personal_tax_accrued"] = col(pit, "accrued", idx)
    z["personal_tax_transition"] = col(pit, "transition", idx); z["personal_tax_coverage"] = col(pit, "coverage", idx)
    z["F_rebate_paid"] = col(reb, "paid", idx)
    for n in ("surcharge", "hyper_tax_change"):
        z["corporate_" + n] = 0.0 if corp is None else corp.groupby("year")[n].sum().reindex(idx).fillna(0.0)
    ACT[c] = z

for a in ANN.values():
    a["tax_total_to_nominal_gdp"] = a[["income_tax_accrued", "consumption_tax_accrued", "corporate_tax_accrued", "other_tax_accrued"]].sum(axis=1) / a.nominal_gdp
for a in ANN.values():
    a["tax4_to_nominal_gdp"] = a[["income_tax_accrued","consumption_tax_accrued","corporate_tax_accrued","other_tax_accrued"]].sum(axis=1)/a.nominal_gdp
A = pd.concat(ANN.values()); Z = pd.concat(ACT.values())
A.to_csv(OUT/"Data/Annual_Comparison.csv", float_format="%.10g")
Z.to_csv(OUT/"Data/Activation_Ledger.csv", float_format="%.10g")
STOCKLIKE = ("_end","_close","_close_all_sectors","_debt","_persons","_payable","capacity","_payable_close","_to_nominal_gdp","_of_deposit")
FLOW = [n for n in A.columns if n != "case" and not n.endswith(STOCKLIKE) and n != "iterations"]
rows = []
for c, a in ANN.items():
    for label, s in (("2045", a.loc[2045]), ("2055", a.loc[2055]), ("cum2027_2055", a[FLOW].sum())):
        r = {"case": c, "policy": CASES[c][1], "label": CASES[c][2], "period": label}; r.update({n: s[n] for n in a.columns if n != "case" and n in s.index}); rows.append(r)
pd.DataFrame(rows).to_csv(OUT/"Data/Selected_and_Cumulative.csv", index=False, float_format="%.10g")

def pair(kind, name, hi, lo):
    d = ANN[hi].drop(columns="case") - ANN[lo].drop(columns="case")
    out = []
    for label, s in (("2045", d.loc[2045]), ("2055", d.loc[2055]), ("cum2027_2055", d[FLOW].sum())):
        r = {"kind": kind, "comparison": name, "minus": f"{hi} - {lo}", "period": label}; r.update(s.to_dict()); out.append(r)
    return out
dec = []
for p in ("F","N3"): dec += pair("政策差（統合・対SQ）", p, p, "SQ")
for p in ("SQ","F","N3"): dec += pair("モデル修正差", f"{p}: M24ae→M24af", f"{p}_AF", f"{p}_AE")
dec += pair("モデル修正差","N3: M24af→M24ag（償還）","N3_AG","N3_AF") + pair("モデル修正差","N3: M24ag→M24ah（混合所得・配当）","N3","N3_AG")
for p in ("SQ","F","N3"): dec += pair("モデル修正差", f"{p}: 償還あり−なし", p, f"{p}_NR")
for c,(t,pol,lab,grp) in CASES.items():
    if grp == "sens": dec += pair("感度（対 統合）", lab, c, pol)
pd.DataFrame(dec).to_csv(OUT/"Data/Differences_Decomposition.csv", index=False, float_format="%.10g")

# ---- household / ROW cash decomposition (cumulative 2027-55) ----
def flows(tag, who):
    d = rd(tag,"ledger.csv"); d = d[d.year>=2027]; r = rd(tag,"repayments.csv"); r = r[r.year>=2027]
    out = {}
    for side,key,sign in (("payee","in",1),("payer","out",-1)):
        for item,g in d[d[side]==who].groupby("item"): out[(key,item)] = [sign*g.paid.sum(), (g.accrued-g.paid).sum()]
        for item,g in r[r[side]==who].groupby("item"):
            out.setdefault((key,item),[0.,0.]); out[(key,item)][0] += sign*g.paid.sum(); out[(key,item)][1] -= g.paid.sum()
    return out
def dep_change(tag, who):
    b = rd(tag,"Balance_Sheets.csv"); b = b[(b.year>=2027)&(b.sector==who)&(b.instrument=="DEP")]; return b.flow.sum()
rows = []
for name, x, y in (("政策差 F−SQ","AH_SQ","AH_F"),("政策差 N3−SQ","AH_SQ","AH_N3"),("混合所得・配当の接続（N3）","AH_N3_NI","AH_N3")):
    for who in ("HH","ROW","NFC"):
        P,Q = flows(x,who), flows(y,who)
        for key in sorted(set(P)|set(Q)):
            p,q = P.get(key,[0.,0.]), Q.get(key,[0.,0.])
            rows.append(dict(comparison=name, sector=who, side=key[0], item=key[1], cash_effect_on_deposit=q[0]-p[0], unpaid_accrual_change=q[1]-p[1]))
        cash = sum(v[0] for v in Q.values())-sum(v[0] for v in P.values()); total = dep_change(y,who)-dep_change(x,who)
        rows.append(dict(comparison=name, sector=who, side="other", item="資産取引・清算その他（台帳の支払以外）", cash_effect_on_deposit=total-cash, unpaid_accrual_change=0.))
        rows.append(dict(comparison=name, sector=who, side="total", item="預金フロー累計の差", cash_effect_on_deposit=total,
                         unpaid_accrual_change=sum(v[1] for v in Q.values())-sum(v[1] for v in P.values())))
pd.DataFrame(rows).to_csv(OUT/"Data/Cash_Decomposition.csv", index=False, float_format="%.10g")

# ---- holder balances (integrated, with the M24q roll ledger) ----
hold = []
for c in ("SQ","F","N3"):
    t = CASES[c][0]
    dr = rd(t,"Debt_Roll_Annual.csv"); sb = rd(t,"Sector_Book.csv")
    sb = sb[sb.instrument=="BOND"].pivot_table(index="year",columns="sector",values="asset",aggfunc="sum")
    kf = rd(t,"Kernel_ON_Fiscal.csv"); deb = {s: kf[kf.scope==s].set_index("year").debt_close for s in ("CENTRAL","LOCAL","SOCIAL_SECURITY")}
    bs = rd(t,"Balance_Sheets.csv"); bs = bs[bs.instrument=="BOND"]
    for y in idx:
        r = dr[(dr.year==y)]; h = r.set_index("holder")
        liab = bs[(bs.year==y)].close_liability.sum(); ast = bs[(bs.year==y)].set_index("sector").close_asset
        row = dict(case=c, year=y, HH=ast.get("HH",0.), NFC=ast.get("NFC",0.), FIN_consolidated=ast.get("FIN",0.),
                   of_which_BANK=sb.loc[y].get("BANK",0.), of_which_BOJ=sb.loc[y].get("BOJ",0.), of_which_INS_PENSION=sb.loc[y].get("INS_PENSION",0.),
                   issuer_liability_all=liab, fiscal_central=deb["CENTRAL"][y], fiscal_local=deb["LOCAL"][y], fiscal_social_security=deb["SOCIAL_SECURITY"][y],
                   extra_redemption=h.loc["TOTAL","extra_redemption"], maturity=h.loc["TOTAL","maturity_redemption"], refunding_net=h.loc["TOTAL","refunding_issue"]-h.loc["TOTAL","extra_redemption"],
                   new_issue=h.loc["TOTAL","new_financing_issue"], roll_identity_residual=h.identity_residual.abs().max())
        row["holders_minus_liability"] = row["HH"]+row["NFC"]+row["FIN_consolidated"]-liab
        row["fin_split_residual"] = row["FIN_consolidated"]-row["of_which_BANK"]-row["of_which_BOJ"]-row["of_which_INS_PENSION"]
        hold.append(row)
H = pd.DataFrame(hold); H.to_csv(OUT/"Data/Holder_Balances.csv", index=False, float_format="%.10g")

# ---- constraint years ----
rows = []
for c,(t,pol,lab,grp) in CASES.items():
    if grp not in ("main","noredeem","sens"): continue
    a, z = ANN[c], ACT[c]; pt = yr(t,"Policy_Tax.csv"); cr = yr(t,"Credit_Annual.csv")
    def years(mask): return ";".join(str(int(y)) for y in mask.index[mask]) if mask.any() else ""
    rows.append(dict(case=c, supply_binds_years=int((a.unrealised_household_demand>1e-8).sum()), credit_rejected_years=years(a.credit_rejected>1e-8),
        demand_constrained_years=years(a.capacity-a.real_gdp_constant_price>1e-8), government_unpaid_years=years(a.government_unpaid_end>1e-8), redemption_cap_binds_years=years(z.redemption_holder_cap_binds>0.5),
        nfc_investment_stop_years=years(a.firm_investment_nominal<=1e-8), n3_vat_below_plan_years=years(pt.rate_standard.reindex(idx)<pt.n3_planned.reindex(idx)-1e-9) if pol=="N3" else "",
        row_unpaid_2055=a.row_unpaid_payable_close.loc[2055], max_iterations=int(rd(t,"Iterations.csv").iteration.max())))
pd.DataFrame(rows).to_csv(OUT/"Data/Constraint_Years.csv", index=False, float_format="%.10g")

# ---- tax rates actually applied ----
rows = []
for c in ("SQ","F","N3"):
    t = CASES[c][0]; pt = yr(t,"Policy_Tax.csv").reindex(idx); pit = yr(t,"Personal_Tax.csv").reindex(idx); corp = rd(t,"Corporate_Tax_Diagnostic.csv")
    cg = corp.groupby("year")[["central","local","profit_proxy"]].sum(); cp = corp.assign(p=corp.profit_proxy.clip(lower=0)).groupby("year").p.sum()
    sb = yr(t,"SS_Burden_Annual.csv").reindex(idx); sp = yr(t,"SS_Policy_Annual.csv").reindex(idx); tr = pit.transition.fillna(0) if "transition" in pit else 0
    for y in idx:
        rows.append(dict(case=c, year=y, consumption_rate_standard=pt.rate_standard[y], consumption_rate_food=pt.rate_food[y],
            income_tax_existing_effective=pit.effective[y], n3_transition=pit.transition[y] if c=="N3" else 0.,
            corporate_effective_rate=(cg.central[y]+cg.local[y])/cp[y], household_premium_relief_amount=sb.relief[y], patient_share=sb.patient_share[y], pension_recipient_ratio=sp.recipient_ratio[y]))
pd.DataFrame(rows).to_csv(OUT/"Data/Applied_Rates.csv", index=False, float_format="%.10g")

# ---- checks ----
checks = []
def chk(i, name, value, ok): checks.append(dict(id=i, check=name, value=value, result="PASS" if ok else "FAIL"))
def hashes(t):
    d = RUNS/("X_"+t); return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in d.rglob("*.csv")}
ref = pd.read_csv(REFH)
for i,(c,t) in enumerate((("IQ0","AH_BASESQ"),("IF0","AH_BASEF"),("IN0","AH_BASEN3")),1):
    x = dict(zip(ref[ref.case==c].file, ref[ref.case==c].sha256)); y = hashes(t); d = sum(x[k]!=y.get(k) for k in x)
    chk(f"A0{i}", f"全切替OFFの{t}がM24開始前の固定基準{c}と一致（不一致ファイル数／{len(x)}）", d, d==0 and len(x)==85)
for i,(x,y) in enumerate((("AF_CQ","AH_OFFSQ"),("AF_CF","AH_OFFF"),("AF_CNI","AH_OFFN3")),4):
    a,b = hashes(x), hashes(y); d = sum(a[k]!=b.get(k) for k in a)+len(set(a)^set(b)); chk(f"A0{i}", f"新切替OFFの{y}がM24af固定{x}と一致（不一致数／{len(a)}）", d, d==0)
def nz(cases, cols): return float(max(ACT[c][cols].abs().to_numpy().max() for c in cases))
SQc = [c for c,v in CASES.items() if v[1]=="SQ" and v[3]!="version"]; Fc = [c for c,v in CASES.items() if v[1]=="F" and v[3]!="version"]; N3c = [c for c,v in CASES.items() if v[1]=="N3" and v[3]!="version"]
F_ONLY = ["F_medical_broadening_output_tax","F_medical_net_payable","F_broadening_EDU_net_payable","F_broadening_RENT_net_payable","F_broadening_FIN_net_payable","F_rebate_paid","corporate_surcharge","corporate_hyper_tax_change"]
N3_ONLY = ["N3_income_tax_WAGE","N3_income_tax_BUSINESS","N3_income_tax_FIN","existing_income_tax_displaced","N3_base_mixed_income","N3_base_dividends"]
x = nz(SQc+N3c, F_ONLY); chk("B01","F固有の税・還元はSQ・N3で0（兆円）", x, x<=1e-12)
x = nz(SQc+Fc, N3_ONLY); chk("B02","N3所得課税はSQ・Fで0（兆円）", x, x<=1e-12)
x = float(max((ACT[c].pension_recipient_ratio-1).abs().max() for c in SQc+Fc)); chk("B03","年金開始年齢の変更はSQ・Fになし", x, x<=1e-12)
x = nz(SQc, ["household_premium_relief","patient_extra_paid_by_household"]); chk("B04","SQに保険料軽減・窓口追加負担なし（兆円）", x, x<=1e-12)
x = float(max((ACT["SQ"][f"exempt_{k}_tax_removed_at_policy_rate"]-ACT["SQ"][f"exempt_{k}_tax_held_at_SQ_rate"]).abs().max() for k in ("EDU","RENT","FIN"))); chk("B05","SQの非課税分離は税収中立（損税解消・広基化なし、兆円）", x, x==0)
p = rd("AH_SQ","Personal_Tax.csv"); p = p[p.year>=2027]; x = float((p.target-p.common).abs().max()); chk("B06","SQの所得税＝現行の実効率×課税標準（置換なし、兆円）", x, x<=1e-8)
d = rd("AH_SQ","Corporate_Tax_Diagnostic.csv"); x = float((d.central+d.local-d.profit_proxy.clip(lower=0)*.218).abs().max()); chk("B07","SQの法人税＝21.8%×正の利益（兆円）", x, x<=1e-6)
z = ACT["SQ"]; L = {2027:.0275,2028:.01,2029:.0625}
x = float(max((z.vat_rate_standard-.10).abs().max(), max(abs(z.vat_rate_food[y]-r) for y,r in L.items()), (z.vat_rate_food.loc[2030:]-.08).abs().max())); chk("B08","SQの消費税率＝10%・食料品8%（2027–29年は成立法）", x, x<=1e-12)
off = hashes("AH_OFFSQ")
for i,(t,lab) in enumerate((("AH_G11","SPE_F_REPAY=ON"),("AH_G13","SPE_F_REBATE=ON")),9):
    b = hashes(t); d = sum(off[k]!=b.get(k) for k in off); chk(f"B{i:02d}", f"反事実：SQに{lab}を与えても全CSVが一致（不一致数）", d, d==0)
for c, t in (("F","F"),("N3","N3")): pass
n = lambda c, col: int((ACT[c][col].abs()>1e-12).sum())
x = min(n("F","F_broadening_EDU_net_payable"), n("F","F_medical_net_payable"), n("F","household_premium_relief"), n("F","patient_extra_paid_by_household"))
chk("B11","F固有の広基化・軽減・窓口が統合Fで実際に発動（最少の発動年数）", x, x>0)
x = min(n("N3","N3_income_tax_WAGE"), n("N3","N3_base_dividends"), n("N3","household_premium_relief"), int((ACT["N3"].pension_recipient_ratio<1-1e-12).sum()))
chk("B12","N3の所得課税・混合所得・配当・軽減・年金開始年齢が発動（最少の発動年数）", x, x>0)
x = float(max(H.holders_minus_liability.abs().max(), H.fin_split_residual.abs().max())); chk("C01","保有主体の合計＝国債負債、FIN内訳の合計＝FIN（兆円）", x, x<=1e-8)
x = float((H.issuer_liability_all-H.fiscal_central-H.fiscal_local-H.fiscal_social_security).abs().max()); chk("C02","台帳の国債負債＝財政の債務（国・地方・社保）", x, x<=1e-8)
x = float(H.roll_identity_residual.max()); chk("C03","借換台帳の恒等式", x, x<=1e-8)
w = w2 = 0.
for c,(t,pol,lab,grp) in CASES.items():
    kf = rd(t,"Kernel_ON_Fiscal.csv"); w = max(w, float(((kf.debt_close-kf.debt_open)-(kf.net_issuance-kf.net_redemption)).abs().max()))
    g = rd(t,"Native_Government_Cash.csv"); w2 = max(w2, float(g.cash_identity.abs().max()), float(g.fin_deposit_counterparty_residual.abs().max()))
chk("C04","債務増減＝発行−償還（全ケース・全区分）", w, w<=1e-8); chk("C05","政府の現金恒等式・銀行の預金負債", w2, w2<=1e-8)
x = int(max(rd(v[0],"Iterations.csv").iteration.max() for v in CASES.values())); chk("C06","反復回数の最大（上限1800）", x, x<=1800)
x = float(max(rd(v[0],"Iterations.csv").groupby("year").tail(1)[["gdp_residual","consumption_residual","income_residual","expenditure_residual"]].abs().max().max() for v in CASES.values()))
chk("C07","各年の最終反復の残差（許容1e-8）", x, x<=1e-8)
x = float(max((ANN[c].real_gdp_constant_price-ANN[c].capacity).abs().max() for c in CASES)); chk("C08_first","（当初の式・事後に不適切と判明：需要が制約する年を含む）固定価格の実質GDP＝供給能力", x, x<=1e-8)
x = float(max((ANN[c].real_gdp_constant_price-ANN[c].capacity).max() for c in CASES))
y = float(max((ANN[c].real_gdp_constant_price-ANN[c].capacity).abs().where(ANN[c].unrealised_household_demand>1e-8, 0.).max() for c in CASES))
chk("C08","実質GDPは供給能力を超えず、未実現需要がある年は能力と一致（事後に定式化）", max(x,y), max(x,y)<=1e-8)
x = float(min(ANN[c].government_deposit_end.min() for c in CASES)); chk("C09","政府預金は負にならない", x, x>=-1e-8)
x = float(max((ANN[c].government_unpaid_end-ANN[c+"_NR"].government_unpaid_end).max() for c in ("SQ","F","N3"))); chk("C10","償還を入れても政府の未払は増えない（対照比）", x, x<=1e-8)
for c,(t,pol,lab,grp) in CASES.items():
    sb = yr(t,"SS_Burden_Annual.csv")
    if sb is None or grp=="version": continue
ms = 0.
for c,(t,pol,lab,grp) in CASES.items():
    sb = yr(t,"SS_Burden_Annual.csv")
    if sb is None: continue
    hh = sum(sb["household_change_"+s] for s in ("PEN","MED","LTC","OTH")); em = sum(sb["employer_change_"+s] for s in ("PEN","MED","LTC","OTH")); tr = sum(sb["treasury_change_"+s] for s in ("PEN","MED","LTC","OTH"))
    ms = max(ms, float((hh+em+tr-(sb.revision_total_MED+sb.revision_total_LTC-sb.copay_public_return-sb.copay_premium_return)).abs().max()))
chk("C11","保険料の相手勘定の恒等式", ms, ms<=1e-9)
pd.DataFrame(checks).to_csv(OUT/"Results/Checks.csv", index=False, float_format="%.10g")
print(pd.DataFrame(checks).to_string(index=False))
raw = []
for c,(t,pol,lab,grp) in CASES.items():
    for f,h in sorted(hashes(t).items()): raw.append(dict(case=c, tag=t, file=f, bytes=(RUNS/("X_"+t)/f).stat().st_size, sha256=h))
for t in ("AH_BASESQ","AH_BASEF","AH_BASEN3","AH_G11","AH_G13"):
    for f,h in sorted(hashes(t).items()): raw.append(dict(case=t, tag=t, file=f, bytes=(RUNS/("X_"+t)/f).stat().st_size, sha256=h))
pd.DataFrame(raw).to_csv(OUT/"Results/Raw_Run_Hashes.csv", index=False)
