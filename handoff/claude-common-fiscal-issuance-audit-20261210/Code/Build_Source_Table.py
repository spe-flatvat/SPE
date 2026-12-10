"""Build Sources/Primary_Source_Table.csv (hand-transcribed primary-source values; every row carries URL, table/row, unit, retrieval date, conversion).
Values were read from MOF / Cabinet Office / repo documents on 2026-12-10 via WebSearch/WebFetch (page text -> model-assisted extraction).
Identities that can be checked (new = construction + special; total = sum of parts) are re-tested in Verify.py.
Usage: python3 -I Build_Source_Table.py OUTPUT_CSV
"""
import csv
import sys

U = "2026-12-10"
M = "https://www.mof.go.jp/"
R = []


def add(id, fy, item, status, basis, val, unit, org, url, loc, conv, note=""):
    R.append(dict(id=id, fiscal_year=fy, item=item, status=status, basis=basis, value=val, unit=unit, source_org=org,
                  url=url, table_row=loc, retrieved=U, conversion=conv, note=note))


P20 = M + "jgbs/issuance_plan/fy2020/issuanceplan201215.pdf"
P22 = M + "jgbs/issuance_plan/fy2022/issuanceplan211224.pdf"
NAMES = ("new_financing_bonds", "construction_bonds", "special_deficit_bonds", "reconstruction_bonds", "fiscal_loan_bonds", "refunding_bonds", "total_issuance")
# FY2020 plan: (new, construction, special, fiscal-loan, refunding, total, reconstruction)
for stat, (n, k, t, fz, r, tot, rec) in {"INITIAL": (32.56, 7.11, 25.45, 12.00, 107.98, 153.46, 0.92),
                                          "AFTER_2ND_SUPP": (90.16, 18.74, 71.42, 54.20, 107.98, 253.26, 0.92),
                                          "AFTER_3RD_SUPP": (112.55, 22.60, 89.96, 40.70, 109.03, 263.07, 0.78)}.items():
    for nm, v in zip(NAMES, (n, k, t, rec, fz, r, tot)):
        add(f"P20_{stat}_{nm}", 2020, nm, stat, "ISSUANCE_PLAN", v, "trn_yen", "MOF", P20, "令和2年度国債発行予定額 表", "oku_yen/10000 (2dp)", "plan, not settlement")
for stat, (n, k, t, rec, fz, r, tot) in {"INITIAL": (43.6, 6.3, 37.3, 0.2, 45.0, 147.2, 236.0), "AFTER_SUPP": (65.7, 9.2, 56.5, 0.0, 15.0, 143.7, 224.4)}.items():
    for nm, v in zip(NAMES, (n, k, t, rec, fz, r, tot)):
        add(f"P21_{stat}_{nm}", 2021, nm, stat, "ISSUANCE_PLAN", v, "trn_yen", "MOF", P22, "令和4年度国債発行予定額 表(令和3年度当初/補正後列)", "oku_yen/10000 (1dp)", "plan, not settlement")
for nm, v in zip(NAMES, (36.9, 6.3, 30.7, 0.2, 25.0, 152.9, 215.0)):
    add(f"P22_INITIAL_{nm}", 2022, nm, "INITIAL", "ISSUANCE_PLAN", v, "trn_yen", "MOF", P22, "令和4年度国債発行予定額 表(令和4年度当初列)", "oku_yen/10000 (1dp)",
        "plan; FY2022 settlement not retrieved; source rounding new 36.9 vs 6.3+30.7=37.0")
T = M + "jgbs/publication/debt_management_report/2022/saimu2022-3-1.pdf"
ACT = {2019: (365819, 91437, 274382, 8100, 125500, 1042383, 1541801), 2020: (1085539, 225960, 859579, 7224, 390751, 1085039, 2568553),
       2021: (656550, 91680, 564870, 400, 150000, 1436633, 2243583)}
for fy, (n, k, t, rec, fz, r, tot) in ACT.items():
    st = "SETTLED" if fy <= 2020 else "AFTER_SUPP_PLAN"
    for nm, v in zip(NAMES, (n, k, t, rec, fz, r, tot)):
        add(f"A{fy}_{nm}", fy, nm, st, "ISSUANCE_TABLE_PROCEEDS", round(v / 10000, 4), "trn_yen", "MOF Debt Management Report 2022", T,
            "(1)国債発行額等の推移 令和元/2/3年度行", "oku_yen/10000",
            "table note: through FY2020 actual, FY2021 after-supplementary plan" if fy == 2021 else "actual")
SET = {2020: "fy2020/kessan_02_06.pdf", 2021: "fy2021/kessan_03_06.pdf", 2024: "fy2024/kessan_06_06.pdf", 2025: "fy2025/kessan_07_05.pdf"}
BASE = M + "policy/budget/budger_workflow/account/"
for fy, k, t in ((2020, 22.595999, 85.957924), (2021, 9.167999, 48.486999), (2024, 9.658999883, 27.479999834), (2025, 10.329999904, 27.013072325)):
    for nm, v in (("construction_bonds_proceeds", k), ("special_deficit_bonds_proceeds", t), ("new_financing_bonds_proceeds", round(k + t, 6))):
        add(f"S{fy}_{nm}", fy, nm, "SETTLED", "SETTLEMENT_PROCEEDS", v, "trn_yen", "MOF 決算説明(国債費)", BASE + SET[fy], "公債の発行実績(収入金)",
            "million_yen/1e6; new=construction+special", "settlement; file kessan_07_05 is 令和7年度")
for fy, v in ((2020, 89.957924), (2021, 56.487), (2024, 32.48), (2025, 30.01307246)):
    add(f"S{fy}_special_limit", fy, "special_deficit_bonds_authorized_limit", "SETTLED", "AUTHORIZED_LIMIT", v, "trn_yen", "MOF 決算説明(国債費)", BASE + SET[fy],
        "特例公債 発行限度額(収入金)", "million_yen/1e6", "authorization, not issuance")
for fy, v in ((2020, 22.596), (2021, 9.168)):
    add(f"S{fy}_construction_limit", fy, "construction_bonds_authorized_limit", "SETTLED", "AUTHORIZED_LIMIT", v, "trn_yen", "MOF 決算説明(国債費)", BASE + SET[fy],
        "建設公債 発行限度額", "million_yen/1e6", "authorization")
G = [(2020, "general_account_expenditure_settled", 147.597358991702, "fy2020/02kessangaiyou.pdf", "歳出決算総額"),
     (2020, "general_account_revenue_settled", 184.578838246032, "fy2020/02kessangaiyou.pdf", "歳入決算総額"),
     (2020, "tax_revenue_settled", 60.821604189959, "fy2020/02kessangaiyou.pdf", "租税及印紙収入 収納済歳入額"),
     (2020, "carried_over_to_next_year", 30.780432468, "fy2020/kessan_02_03.pdf", "翌年度繰越額"),
     (2020, "unused_amount", 3.888040581, "fy2020/kessan_02_03.pdf", "不用額"),
     (2020, "supplementary_additions_total", 79.440007626, "fy2020/kessan_02_03.pdf", "予算補正追加額"),
     (2020, "initial_budget_expenditure", 102.657971326, "fy2020/kessan_02_03.pdf", "当初予算額"),
     (2021, "general_account_expenditure_settled", 144.649514060129, "fy2021/03kessangaiyou.pdf", "歳出決算総額"),
     (2021, "general_account_revenue_settled", 169.403101970186, "fy2021/03kessangaiyou.pdf", "歳入決算総額"),
     (2021, "tax_revenue_settled", 67.037885435887, "fy2021/03kessangaiyou.pdf", "租税及印紙収入 収納済歳入額"),
     (2021, "carried_over_to_next_year", 22.4272, "fy2021/kessan_03_01.pdf", "翌年度繰越額 224,272億円"),
     (2021, "unused_amount", 6.3028, "fy2021/kessan_03_01.pdf", "不用額 63,028億円")]
for fy, nm, v, u, loc in G:
    add(f"G{fy}_{nm}", fy, nm, "SETTLED", "SETTLEMENT", round(v, 6), "trn_yen", "MOF 決算の概要", BASE + u, loc, "yen/1e12 or thousand_yen/1e9", "settlement; settled outlay differs from post-supplementary budget")
for fy, nm, v, loc in ((2020, "debt_service_settled", 22.325552116, "国債費 支出済歳出額"), (2020, "interest_transfer_settled", 7.351222097, "公債利子等繰入"),
                       (2020, "redemption_transfer_settled", 14.588842086, "公債等償還費繰入"), (2021, "debt_service_settled", 24.589323006, "国債費 支出済歳出額"),
                       (2021, "interest_transfer_settled", 7.169449388, "公債利子等繰入"), (2021, "redemption_transfer_settled", 17.050617135, "公債等償還費繰入")):
    add(f"D{fy}_{nm}", fy, nm, "SETTLED", "SETTLEMENT", v, "trn_yen", "MOF 決算説明", BASE + SET[fy], loc, "thousand_yen/1e9",
        "General Account transfers to the Debt Consolidation Fund; not the interest bill itself")
for fy, nm, v, loc in ((2019, "ordinary_jgb_outstanding", 886.6945, "令和元"), (2020, "ordinary_jgb_outstanding", 946.6468, "令和2"),
                       (2021, "ordinary_jgb_outstanding", 1004.5058, "令和3(補正後見込み)"), (2022, "ordinary_jgb_outstanding", 1026.4897, "令和4(予算)")):
    add(f"B{fy}_{nm}", fy, nm, "SETTLED" if fy <= 2020 else "PROJECTED", "STOCK_END_FY", v, "trn_yen", "MOF Debt Management Report 2022", T, "普通国債残高 " + loc,
        "oku_yen/10000", "face-value basis")
for fy, v in ((2019, 159.1), (2020, 176.8), (2021, 184.3), (2022, 181.8)):
    add(f"B{fy}_debt_to_gdp", fy, "ordinary_jgb_outstanding_to_gdp", "SETTLED" if fy <= 2020 else "PROJECTED", "STOCK_END_FY", v, "percent", "MOF Debt Management Report 2022",
        T, "国債残高/GDP", "as published", "denominator is MOF's GDP vintage")
CA = "https://www5.cao.go.jp/j-j/wp/wp-je24/h11_data01.html"
for fy, v in ((2018, 556570.5), (2019, 556802.7), (2020, 538827.3), (2021, 554834.6), (2022, 568663.4), (2023, 597272.6)):
    add(f"N{fy}_nominal_gdp", fy, "nominal_gdp_fiscal_year", "SETTLED", "SNA", round(v / 1000, 4), "trn_yen", "Cabinet Office 国民経済計算 (経済財政白書 データ表)", CA,
        "年度統計 国民経済計算(1/5) 名目GDP", "10億円/1000", "2022年度国民経済計算(2015年基準) vintage; WebFetch stored copy dated 2026-10-26")
add("N2020_gdp_growth_nominal", 2020, "nominal_gdp_growth", "SETTLED", "SNA", -3.2, "percent", "Cabinet Office", CA, "名目前年度比", "as published")
add("N2020_gdp_growth_real", 2020, "real_gdp_growth", "SETTLED", "SNA", -3.9, "percent", "Cabinet Office", CA, "実質前年度比", "as published")
CAO = "https://www5.cao.go.jp/keizai-shimon/kaigi/minutes/2020/0529/shiryo_01.pdf"
add("E2020_emergency_package_scale", 2020, "emergency_economic_package_project_scale", "PLAN", "PROJECT_SCALE", 117.1, "trn_yen", "MOF Debt Management Report 2020",
    M + "jgbs/publication/debt_management_report/2020/saimu2020-1-3.pdf", "令和2年4月20日 緊急経済対策 事業規模", "as published",
    "project scale incl. private, loans, FILP: not General Account outlay and not net fiscal stimulus")
add("E2020_supp1_new_bonds_added", 2020, "supp1_new_bonds_added", "PLAN", "BUDGET", 25.7, "trn_yen", "Cabinet Office (Aso submission 2020-05-29)", CAO, "2次補正後フレーム 公債金 1次補正", "as published")
add("E2020_supp2_new_bonds_added", 2020, "supp2_new_bonds_added", "PLAN", "BUDGET", 31.9, "trn_yen", "Cabinet Office (Aso submission 2020-05-29)", CAO, "同 2次補正", "as published")
add("E2020_supp3_expenditure_added", 2020, "supp3_expenditure_added", "PLAN", "BUDGET", 19.176133, "trn_yen", "MOF 主計局 補正予算(第3号)説明",
    M + "budget/budger_workflow/budget/fy2020/sy020407/sy030118b.pdf", "歳出の追加 合計", "million_yen/1e6")
add("E2020_supp3_new_bonds_added", 2020, "supp3_new_bonds_added", "PLAN", "BUDGET", 22.395, "trn_yen", "MOF 主計局",
    M + "budget/budger_workflow/budget/fy2020/sy020407/sy030118c.pdf", "歳入補正 公債金", "million_yen/1e6", "construction 3.858 + special 18.537")
add("E2020_supp3_tax_change", 2020, "supp3_tax_revenue_change", "PLAN", "BUDGET", -8.388, "trn_yen", "MOF 主計局",
    M + "budget/budger_workflow/budget/fy2020/sy020407/sy030118c.pdf", "歳入補正 租税及印紙収入", "million_yen/1e6")
FS = M + "policy/budget/report/public_finance_fact_sheet/fy2024/national/point.renketu.pdf"
add("Y2023_weighted_avg_coupon", 2023, "ordinary_jgb_weighted_avg_coupon_end_FY2023", "SETTLED", "COUPON", 0.77, "percent", "MOF 国の財務書類", FS, "普通国債の利率加重平均 令和6年3月末", "as published")
add("Y2024_weighted_avg_coupon", 2024, "ordinary_jgb_weighted_avg_coupon_end_FY2024", "SETTLED", "COUPON", 0.83, "percent", "MOF 国の財務書類", FS, "普通国債の利率加重平均 令和7年3月末", "as published")
add("G2024_general_account_expenditure_settled", 2024, "general_account_expenditure_settled", "SETTLED", "SETTLEMENT", 123.02399862958, "trn_yen", "MOF 令和6年度決算の概要",
    BASE + "fy2024/06kessangaiyou.pdf", "歳出決算総額", "yen/1e12")
RP = "specifications/RP-022.md @8641866a9012ed76ba093542a41b0cc4a2e6009c (repo; cites MOF)"
for id_, fy, nm, v, loc in (("R2026_new_init", 2026, "new_financing_bonds_initial_budget", 29.5840, "§17.2"), ("R2026_construction_init", 2026, "construction_bonds_initial_budget", 6.7160, "§17.2"),
                            ("R2026_special_init", 2026, "special_deficit_bonds_initial_budget", 22.8680, "§17.2"), ("R2026_new_supp1", 2026, "new_financing_bonds_after_supp1", 32.697504625, "§17.2"),
                            ("R2026_special_supp1", 2026, "special_deficit_bonds_after_supp1", 25.981504625, "§17.2"), ("R2026_refund_init", 2026, "refunding_bonds_initial_plan", 135.7586, "§21.5"),
                            ("R2026_gross_init", 2026, "gross_issuance_initial_plan", 180.6920, "§21.5"), ("R2025_new_supp", 2025, "new_financing_bonds_supp_plan", 40.3431, "§21.5"),
                            ("R2025_refund_supp", 2025, "refunding_bonds_supp_plan", 134.7243, "§21.5"), ("R2025_gross_supp", 2025, "gross_issuance_supp_plan", 189.5869, "§21.5"),
                            ("R2025_stock_actual", 2025, "ordinary_jgb_stock_actual_FY2025", 1104.2984, "§22.2"), ("R2024_stock_actual", 2024, "ordinary_jgb_stock_actual_FY2024", 1079.7344, "§22.2")):
    add(id_, fy, nm, "REPO_DOCUMENTED", "STOCK" if "stock" in nm else "BUDGET_OR_PLAN", v, "trn_yen", "SPE repo RP-022 (cites MOF)", RP, loc, "as documented",
        "actual stock" if "stock" in nm else "budget authorization or plan, not an issuance result")
with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(R[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(R)
print(len(R), "rows ->", sys.argv[1])
