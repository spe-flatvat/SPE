"""Fiscal_Parameter_Basis.csv: model inputs (read from the extracted fixed fiscal rows) beside minimal public statistics.
Public figures were retrieved on 2026-12-09 via WebSearch (the workspace shell cannot reach the sites); each row gives the URL, table and basis.
Usage: python3 -I Build_Parameter_Basis.py RESULTS_DIR"""
import csv
import sys
from pathlib import Path

RES = Path(sys.argv[1])
G = {(r["mode"], r["condition"], r["path"], r["policy"], r["scope"], int(r["year"])): r for r in csv.DictReader(open(RES / "Fiscal_Inputs_GFS.csv", encoding="utf-8"))}
u = ("COMMON_CELL", "C", "NEGATIVE_M05", "N3")
c26, g26, l26, s26 = (G[(*u, s, 2026)] for s in ("CENTRAL", "GENERAL_GOVERNMENT", "LOCAL", "SOCIAL_SECURITY"))
f = lambda r, k: float(r[k])
gdp26 = f(g26, "nominal_gdp")
M = "https://www.mof.go.jp/"
rows = [
 # model side
 ("M1", "model", "central opening conditional debt 2026", f(c26, "conditional_opening_debt"), "trn yen", "model 2026 opening", "model construct (face/book unspecified)", "CENTRAL", "C4 GFS Annual.csv", "", "Not a real-debt level: base stock supplied to the conditional account"),
 ("M2", "model", "general-government opening conditional debt 2026", f(g26, "conditional_opening_debt"), "trn yen", "model 2026 opening", "model construct", "GENERAL_GOVERNMENT", "C4 GFS Annual.csv", "", f"= central+local+SS minus consolidation elimination {f(c26,'conditional_opening_debt')+f(l26,'conditional_opening_debt')+f(s26,'conditional_opening_debt')-f(g26,'conditional_opening_debt'):.3f}"),
 ("M3", "model", "central / GG opening conditional financial assets 2026", f"{f(c26,'conditional_opening_assets'):.3f} / {f(g26,'conditional_opening_assets'):.3f}", "trn yen", "model 2026 opening", "model construct", "CENTRAL / GG", "C4 GFS Annual.csv", "", "constant over 2026-2055 in the fixed account (no acquisition/disposal)"),
 ("M4", "model", "central borrowing rate (interest paid / opening debt)", f(c26, "conditional_interest_paid") / f(c26, "conditional_opening_debt"), "per year", "constant 2026-2055", "implied", "CENTRAL", "C4 GFS Annual.csv", "", "constant; no maturity ladder or market-rate path in the inputs"),
 ("M5", "model", "central asset yield (interest received / opening assets)", f(c26, "conditional_interest_received") / f(c26, "conditional_opening_assets"), "per year", "constant", "implied", "CENTRAL", "C4 GFS Annual.csv", "", ""),
 ("M6", "model", "central new-issuance cap", f(c26, "conditional_new_issuance_cap"), "trn yen/yr", "constant", "model", "CENTRAL", "C4 GFS Annual.csv", "", "cap binds in SQ/F deficit years from ~2040; remainder is conditional_uncovered_accrual_need"),
 ("M7", "model", "central conditional refunding (gross redemption) 2026", f(c26, "conditional_gross_redemption"), "trn yen", "2026", "model", "CENTRAL", "C4 GFS Annual.csv", "", "refunding is constant-share and neutral to the net stock; not a maturity ladder"),
 ("M8", "model", "2026 nominal GDP", gdp26, "trn yen", "2026", "model", "GG", "C4 GFS Annual.csv", "", f"central opening debt/GDP {100*f(c26,'conditional_opening_debt')/gdp26:.1f}%, GG {100*f(g26,'conditional_opening_debt')/gdp26:.1f}%"),
 # public side
 ("S1", "public", "MOF ordinary government bonds (普通国債) outstanding", 1104.2984, "trn yen", "2026-03-end", "face value (額面), includes state-held JGBs", "central government", M + "jgbs/reference/gbb/202603.html", "国債及び借入金並びに政府保証債務現在高 table 1", "FILP bonds and borrowings listed separately; total incl. T-bills 1,343.8426 trn"),
 ("S2", "public", "MOF JGBs + borrowings + T-bills total", 1343.8426, "trn yen", "2026-03-end", "face value", "central government (incl. intra-government holdings)", M + "jgbs/reference/gbb/202603.html", "same table, total row", "note 2 of the series: includes JGBs held by the state and intra-government borrowing"),
 ("S3", "public", "MOF FY2026 JGB redemption due (要償還額) / refunding bond proceeds (借換債収入)", "150.31 / 132.28", "trn yen", "FY2026", "budget-basis flow", "central government (debt consolidation fund account)", M + "policy/budget/topics/outlook/sy2026b.htm", "後年度歳出歳入への影響試算 (令和8年2月), FY2026 row", "model central gross redemption 135.759 is -9.7% vs 要償還額 and +2.6% vs 借換債収入; different definitions, not reconciled"),
 ("S4", "public", "MOF FY2026 interest payments etc. (利払費等) and year-end bond balance", "13.18 / 1,132.49", "trn yen", "FY2026", "budget-basis flow / year-end 公債残高", "central government", M + "policy/budget/topics/outlook/sy2026b.htm", "same table", f"implied ~1.2% of year-end balance (FY2030 24.49/ FY2029-end 1,182.2 = 2.1%) vs model central {100*f(c26,'conditional_interest_paid')/f(c26,'conditional_opening_debt'):.2f}%: model rate is below the MOF assumed path, so the +1pp/+2pp rate variants bracket it (experimental)"),
 ("S5", "public", "MOF FY2026 JGB service cost (国債費) budget", 31.2758, "trn yen", "FY2026 draft (2025-12-26)", "budget basis", "central government general account", M + "about_mof/mof_budget/budget/fy2026/20251226.html", "財務省所管予算概算 table 2 (債務償還費 18.2086)", "debt redemption through the fixed-rate sinking rule is budgeted as part of 国債費, not as primary expenditure"),
 ("S6", "public", "General government gross / net debt to GDP (flow of funds)", "199.3% / 55.3%", "%", "2026-06-end (2026-03-end: 203.6% / 62.2%)", "market value (flow of funds)", "general government (central+local+social security funds)", "https://www.dlri.co.jp/report/macro/665846.html", "secondary commentary quoting BOJ 資金循環統計 (BOJ primary table not retrieved)", f"model GG opening conditional debt/GDP = {100*f(g26,'conditional_opening_debt')/gdp26:.1f}% (book/conditional); different valuation and scope"),
 # unobtained
 ("U1", "unobtained", "Cabinet Office SNA general-government balance sheet / net financial liabilities", "", "", "", "", "", "", "", "not retrieved; needed to reconcile model GG assets 754.4 trn"),
 ("U2", "unobtained", "BOJ flow-of-funds primary tables (GG financial assets/liabilities by instrument)", "", "", "", "", "", "", "", "only a secondary summary retrieved"),
 ("U3", "unobtained", "JGB average residual maturity / average coupon (MOF debt management report 2026)", "", "", "", "", "", "", "", "figure text not extractable here; therefore no maturity ladder and gross issuance is not reported (net financing only)"),
 ("U4", "unobtained", "Public pension reserve (GPIF etc.) and local-government bond balance as of 2026", "", "", "", "", "", "", "", "model SS assets 381.4 trn and local debt 158.2 trn are not verified against public statistics"),
]
with open(RES / "Fiscal_Parameter_Basis.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["id", "kind", "item", "value", "unit", "time", "price_or_face_basis", "consolidation_scope", "source_url", "table_or_series", "comparability_note"])
    for r in rows:
        w.writerow([f"{x:.6f}" if isinstance(x, float) else x for x in r])
print(len(rows), "rows")
