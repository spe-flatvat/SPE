"""FY2024 bridge: MHLW by-system cells -> SNA social security funds.  bridge.py EVIDENCE_CELLS SOURCE_BRIDGE OUT_DIR.  Python -I -B."""
import sys
import pandas as pd
ev, sb, out = sys.argv[1:4]
# General-budget programmes are general government social assistance, not social security funds.
NOT_FUNDS = ("24.国家公務員恩給", "25.地方公務員恩給", "26.公衆衛生", "27.生活保護", "28.社会福祉", "29.雇用対策", "30.戦争犠牲者")
e = pd.read_csv(ev)
S = e.pivot_table(index="sector", columns="field", values="value_trn", aggfunc="sum", sort=False).fillna(0.0)
assert set(NOT_FUNDS) <= set(S.index)
S["med_all"] = S.med + S.med_wa
S["ben_oth"] = (S.ben_total - S.med_all - S.pen - S.ltc).clip(lower=0)
ben = pd.DataFrame({"PEN": S.pen, "MED": S.med_all, "LTC": S.ltc, "OTH": S.ben_oth})
w = ben.div(ben.sum(axis=1).replace(0, float("nan")), axis=0).fillna(0.0); w.loc[ben.sum(axis=1) == 0, "OTH"] = 1.0
rows = []
for cover, keep in (("ALL_MHLW_SYSTEMS", S.index), ("SOCIAL_SECURITY_FUNDS", S.index.difference(NOT_FUNDS, sort=False)), ("GENERAL_BUDGET_PROGRAMMES", pd.Index(NOT_FUNDS))):
    for f in ("PEN", "MED", "LTC", "OTH"):
        x, v = S.loc[keep], w.loc[keep, f]
        r = dict(coverage=cover, scheme=f)
        for k in ("c_ins", "c_emp", "state", "oth_pub", "cap_inc", "oth_rec", "admin"): r[k] = float((x[k] * v).sum())
        r["levy_net"] = float(((x.tr_in - x.tr_out) * v).sum())
        r["benefits"] = float(ben.loc[keep, f].sum())
        r["contributions"] = r["c_ins"] + r["c_emp"] + r["levy_net"]; r["public"] = r["state"] + r["oth_pub"]
        r["balance_before_capital_income"] = r["contributions"] + r["public"] + r["oth_rec"] - r["benefits"] - r["admin"]
        r["balance_incl_capital_income"] = r["balance_before_capital_income"] + r["cap_inc"]
        rows.append(r)
T = pd.DataFrame(rows); T.to_csv(f"{out}/FY2024_Scheme_Bridge_M24s.csv", index=False, float_format="%.6f")
F = S.loc[S.index.difference(NOT_FUNDS, sort=False)]
b = pd.read_csv(sb); b = b[(b.year == 2024) & (b.scope == "SOCIAL_SECURITY")].set_index("variable").amount_trn.astype(float)
cash_mhlw = float(F.pen.sum() + F.unemp.sum() + F.fam.sum()); kind_mhlw = float(F.med_all.sum() + F.ltc.sum())
items = [("contributions (insured + employer)", float((S.c_ins + S.c_emp).sum()), float((F.c_ins + F.c_emp).sum()), b["social"], "inter-system transfers net to zero and are excluded"),
         ("public funding (national + local)", float((S.state + S.oth_pub).sum()), float((F.state + F.oth_pub).sum()), b["transfer_in"], ""),
         ("capital income", float(S.cap_inc.sum()), float(F.cap_inc.sum()), b["interest_in"], "MHLW includes dividends / returns that SNA interest-type income does not"),
         ("benefits: pension + unemployment + family (cash)", float(S.pen.sum() + S.unemp.sum() + S.fam.sum()), cash_mhlw, b["ss_cash"], "remainder is mostly other cash (sickness, maternity, accident)"),
         ("benefits: medical + long-term care (in kind)", float(S.med_all.sum() + S.ltc.sum()), kind_mhlw, b["ss_kind"], "MHLW medical includes some cash-like items"),
         ("benefits: total", float(S.ben_total.sum()), float(F.ben_total.sum()), b["benefits"], ""),
         ("administration", float(S.admin.sum()), float(F.admin.sum()), b["payroll"] + b["supplies"], "SNA = compensation + intermediate consumption")]
R = pd.DataFrame(items, columns=["item", "mhlw_all_systems", "mhlw_fund_systems", "sna_social_security_funds", "note"])
R["gap_fund_minus_sna"] = R.mhlw_fund_systems - R.sna_social_security_funds
R.to_csv(f"{out}/FY2024_Definition_Bridge_M24s.csv", index=False, float_format="%.6f")
print(R.drop(columns="note").round(2).to_string(index=False))
print(T[["coverage", "scheme", "contributions", "public", "cap_inc", "oth_rec", "benefits", "balance_before_capital_income", "balance_incl_capital_income"]].round(2).to_string(index=False))
