"""Diagnostics of the three 2026 UNID settlements from fixed outputs and primary tables only (no model recompute, no series recalculation).
Static arithmetic and counterparty classification; not causal and not an endogenous GDP effect."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, gov_transfer as G
from math import fsum
import openpyxl
I, OUT, DATA = sys.argv[1], sys.argv[2], sys.argv[3]
def w(d, name, hdr, rows_):
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as fh:
        c = csv.writer(fh, lineterminator="\n"); c.writerow(hdr); c.writerows(rows_)
f = C.num
UT = C.rows(I, "wk", "Results/UNID_2026_Transactions.csv"); WF = C.rows(I, "wk", "Results/UNID_Anchor_Waterfall.csv"); LED = C.rows(I, "wk", "Results/Common_Anchor_Event_Ledger.csv"); UA = C.rows(I, "wk", "Results/UNID_Annual.csv")
SERIES = ["SQ_BS", "F_BS", "N3_BS", "N3_BOTH_BS"]
# 1. reproduction of the three settlements
KEY = {"GOV->UNID": ("GOV", "UNID", "gov_expenditure_unclassified_payee"), "SS_OTH->UNID": ("SS_OTH", "UNID", "ss_inkind_nonmarket_provision_unclassified"), "UNID->GOV": ("UNID", "GOV", "other_revenue_unclassified_payer")}
rep = []; per = {}
for s in SERIES:
    tot = 0.0
    for lab, (a, b, it) in KEY.items():
        acc = [r for r in UT if r["series"] == s and r["stage"] == "NATIVE_ACCRUAL" and r["item"] == it]; cash = [r for r in UT if r["series"] == s and r["stage"] == "FCE_CASH" and r["item"] == it and r["payer"] == a and r["payee"] == b]
        A = f(acc[0]["amount"]); K = f(cash[0]["unid_cash_net"]); per[(s, lab)] = (A, f(cash[0]["cash"]), K); tot += K
    per[(s, "SUM")] = tot
for lab in KEY:
    A, cash, K = per[("SQ_BS", lab)]
    rep.append([lab, KEY[lab][2], A, cash, A - cash, K, "; ".join("%s=%.12f" % (s, per[(s, lab)][2]) for s in SERIES), len({round(per[(s, lab)][2], 12) for s in SERIES}) == 1])
rep.append(["SUM", "UNID cash net 2026", "", "", "", per[("SQ_BS", "SUM")], "", len({round(per[(s, "SUM")], 10) for s in SERIES}) == 1])
w(OUT, "Settlement_Reproduction.csv", ["settlement", "item", "accrued_trn", "cash_trn", "unpaid_trn", "unid_cash_net_trn", "per_series_unid_cash_net", "identical_across_4_series"], rep)
dep26 = f([r for r in UA if r["series"] == "SQ_BS" and r["year"] == "2026"][0]["deposit_close"])
wfl = [[r["stage"], r["increment"], r["running_value"], r["basis"]] for r in WF]
w(OUT, "UNID_Waterfall_Copy.csv", ["stage", "increment", "running_value", "basis"], wfl)
# 2. observed GFS FY2024 (general government, FY2024) with cells: central EV, local EW, SS EX, adjustment EY, GG EZ
wb = openpyxl.load_workbook(C.path(I, "gfs", "SNA2024_GFS.xlsx"), data_only=True); ws = wb["経常・資本取引"]
ROWS = [(64, "other revenue"), (65, "property income"), (66, "interest received"), (67, "dividends"), (68, "quasi-corporate withdrawals"), (69, "investment income payments"), (70, "rent received"), (72, "sales of goods and services"), (77, "fines"), (78, "other transfers n.e.c."),
        (79, "other current transfers n.e.c."), (80, "other capital transfers n.e.c."), (81, "non-life insurance premiums/claims"), (85, "total expense"), (86, "compensation of employees"), (93, "use of goods and services"), (94, "consumption of fixed capital"), (95, "interest paid"),
        (99, "subsidies"), (107, "grants paid"), (117, "social benefits"), (119, "social security cash benefits"), (120, "social security in-kind benefits"), (121, "social assistance"), (122, "social assistance cash"), (123, "social assistance in-kind"),
        (124, "employment-related benefits"), (127, "other expense"), (134, "other transfers paid"), (146, "net acquisition of non-financial assets"), (147, "fixed assets (net)"), (8, "total revenue")]
obsd = {}; led = []
for r, lab in ROWS:
    v = {}
    for col, nm in (("EV", "CENTRAL"), ("EW", "LOCAL"), ("EX", "SS"), ("EY", "ADJ"), ("EZ", "GG")):
        x = ws[f"{col}{r}"].value; v[nm] = float(x) / 1000 if isinstance(x, (int, float)) else None
        led.append(["GFS_%s_%s%d" % (nm, col, r), "内閣府ESRI SNA 一般政府部門別勘定(GFS形式)", C.FIXED["gfs"][1] + "SNA2024_GFS.xlsx", "経常・資本取引", f"{col}{r}", str(ws.cell(r, 1).value).strip(), nm, "JPY_BILLION->trn", "FY2024 (令和6年度)", x, v[nm], "固定CommitからgitでBlob取得、実バイト照合"])
    obsd[r] = v
def og(r, k="GG"): return obsd[r][k]
w(OUT, "Observed_GFS_FY2024.csv", ["row", "item", "CENTRAL", "LOCAL", "SS", "ADJ", "GG"], [[r, lab, obsd[r]["CENTRAL"], obsd[r]["LOCAL"], obsd[r]["SS"], obsd[r]["ADJ"], obsd[r]["GG"]] for r, lab in ROWS])
S6 = C.rows(I, "sna", "Data/Extracted/2024s6_jp.csv"); s6 = {}
for r in S6:
    if r["period"] == "2024" and r["period_basis"] == "FY" and r["value"] != "":
        it = r["item"].strip(); s6.setdefault(it, {})[r["column_header"] or "CENTRAL"] = (f(r["value"]) / 1000, r["cell"])
def s6v(prefix, col):
    for k, v in s6.items():
        if k.startswith(prefix) and col in v: return v[col]
    return (None, None)
for lab, pre in (("nonmarket in-kind", "ａ．現物社会移転（非市場産出）"), ("market in-kind purchases", "ｂ．現物社会移転（市場産出の購入）"), ("individual consumption", "（１）現物社会移転（個別消費支出）"), ("final consumption", "１７．最終消費支出")):
    for col in ("地方政府", "社会保障基金", "合計", "CENTRAL"):
        v, cl = s6v(pre, col)
        if v is not None: led.append(["SNA_s6_%s_%s" % (lab.replace(" ", "_"), cl), "内閣府ESRI SNA 一般政府内訳 経常・資本取引", C.FIXED["sna"][1] + "Data/Extracted/2024s6_jp.csv", "経常・資本取引", cl, pre, col, "JPY_BILLION->trn", "FY2024", v * 1000, v, "固定CommitからgitでBlob取得、実バイト照合"])
NMK, NMK_SS, NMK_LOC, NMK_GG = s6v("ａ．現物社会移転（非市場産出）", "合計")[0], s6v("ａ．現物社会移転（非市場産出）", "社会保障基金")[0], s6v("ａ．現物社会移転（非市場産出）", "地方政府")[0], s6v("ａ．現物社会移転（非市場産出）", "合計")[0]
IND_GG, IND_SS, IND_LOC = s6v("（１）現物社会移転（個別消費支出）", "合計")[0], s6v("（１）現物社会移転（個別消費支出）", "社会保障基金")[0], s6v("（１）現物社会移転（個別消費支出）", "地方政府")[0]
MKT_SS = s6v("ｂ．現物社会移転（市場産出の購入）", "社会保障基金")[0]
R31 = {r["item"]: (f(r["value"]) / 1e6, r["cell"]) for r in C.rows(I, "sna", "Data/Extracted/R06-31.csv") if r["period"] == "2024" and r["unit"] == "JPY_MILLION" and f(r["value"]) > 1000}
for it, (v, cl) in R31.items(): led.append(["MHLW_R06-31_" + cl, "国立社会保障・人口問題研究所 社会保障費用統計(制度別給付費)", C.FIXED["sna"][1] + "Data/Extracted/R06-31.csv", "R06-31", cl, it, "", "JPY_MILLION->trn", "FY2024", v * 1e6, v, "固定CommitからgitでBlob取得、実バイト照合"])
w(DATA, "Primary_Source_Ledger.csv", ["id", "source", "file_in_fixed_commit", "sheet", "cell", "original_item", "scope_or_column", "unit", "point_in_time", "value_raw", "value_trn_jpy", "route"], led)
# 3. comparisons
ledv = {}
for r in LED:
    if r["phase"] == "NATIVE_ACCRUAL" and r["year"] == "2026": ledv[r["item"] + "|" + r["payer"] + ">" + r["payee"]] = f(r["amount_nominal_trn"])
mk = ledv["ss_inkind_market_purchases|SS>NFC"]; nm = ledv["ss_inkind_nonmarket_provision_unclassified|SS>UNID"]; mdl_tot = mk + nm; mdl_sh = nm / mdl_tot
cmp_ = []
def add(topic, item, model, obs, note): cmp_.append([topic, item, model, obs, (None if model is None or obs is None else model - obs), (None if model is None or not obs else model / obs), note])
add("SS in-kind", "model non-market share of SS in-kind (17.830/64.398)", mdl_sh, NMK / IND_GG, "equals the general-government-wide non-market share (21.360/77.145), not the SS share")
add("SS in-kind", "SS-specific observed non-market share (2.301/53.916)", None, NMK_SS / IND_SS, "observed SS: market purchases 51.615 of 53.916")
add("SS in-kind", "local-government observed non-market in-kind (17.157)", nm, NMK_LOC, "model SS_OTH non-market provision vs local government non-market in-kind transfers")
add("SS in-kind", "SS total in-kind (model market+non-market vs observed SS)", mdl_tot, IND_SS, "model SS in-kind exceeds the observed SS total")
add("SS in-kind", "SS_OTH non-market vs 社会福祉+公衆衛生 benefits (R06-31 AN18+AN19)", nm, R31["社会福祉"][0] + R31["公衆衛生"][0], "welfare service and public health benefits")
UP = C.rows(I, "inc", "Results/Government_Upstream.csv"); u27 = [r for r in UP if r["year"] == "2027"][0]
pay, sup, cap, dep, unk = f(u27["payroll"]), f(u27["supplies"]), f(u27["gross_capital"]), f(u27["depreciation"]), f(u27["unknown"])
acc_gov = ledv["gov_expenditure_unclassified_payee|GOV>UNID"]
add("GOV outlay", "2026 anchor accrued vs 2027 regular-rule payroll+supplies+unclassified", acc_gov, pay + sup + unk, "same concept after the regular-year decomposition (2027, model)")
exc = acc_gov - (pay + sup + unk)
add("GOV outlay", "excess of the 2026 anchor over the 2027-rule concept", exc, None, "size compared below")
GFCF = og(147) + og(94)
add("GOV outlay", "excess vs observed GG gross fixed capital (net fixed assets + CFC)", exc, GFCF, "observed FY2024 EZ147+EZ94")
add("GOV outlay", "excess vs observed GG consumption of fixed capital", exc, og(94), "non-cash")
add("GOV outlay", "excess vs 2027 rule gross capital", exc, cap, "model 2027")
obs_c = og(86) + og(93) + og(94) + og(121) + og(124) + og(127) + og(107)
add("GOV outlay", "observed analogue incl. CFC (comp + goods + CFC + assistance + employment benefits + other expense + grants)", acc_gov, obs_c, "FY2024 GG")
add("GOV outlay", "observed analogue excl. CFC", acc_gov, obs_c - og(94), "FY2024 GG")
add("GOV outlay", "2027-rule payroll vs observed GG compensation", pay, og(86), "model 2027 vs FY2024")
add("GOV outlay", "2027-rule supplies vs observed GG use of goods and services", sup, og(93), "model 2027 vs FY2024")
oth = ledv["other_revenue_unclassified_payer|UNID>GOV"]; obs_nt = og(64) - og(66)
add("non-tax", "2026 other revenue vs observed GG other revenue excluding interest", oth, obs_nt, "FY2024 EZ64-EZ66")
GR = C.rows(I, "inc", "Results/Government_Receipt_Bridge.csv"); g27 = {r["item"]: f(r["accrued"]) for r in GR if r["year"] == "2027"}
add("non-tax", "2027 regular-year classified total vs observed", fsum(g27.values()), obs_nt, "ratio is common to all components")
w(OUT, "Comparisons.csv", ["topic", "item", "model_value", "observed_or_reference", "difference", "ratio", "note"], cmp_)
# 4. nature map
nat = [["GOV->UNID", "gov_expenditure_unclassified_payee", acc_gov, 104.77236864588545, "政府の購入・給与・その他支出・資本関連の残余(旧アンカー式)", "UNCLASSIFIED_OUTLAY",
        "直接同定: 社会扶助9.490→家計、海外移転0.697→海外(既存)。根拠付き推計候補: 給与(HH)・中間購入(NFC)・資本(NFC or 非現金CFC)の規模は2027年規則と観測GFSで確認、2026年適用は未実行。未同定: 残り(その他支出・移転の受取先)",
        "給与はNFC→HH賃金259.49と二重になり得る(既存分離が必要)。240需要残余(非現金UNID→NFC)に政府購入が含まれ得る。CFCは非現金。"],
       ["SS_OTH->UNID", "ss_inkind_nonmarket_provision_unclassified", nm, 14.918024725918006, "現物社会移転(非市場産出)の代理請求。モデルはGG全体の非市場比率27.69%を社保に適用。観測の非市場現物移転は主に地方政府(17.157)。", "NONMARKET_INKIND",
        "直接同定: なし(受取先)。根拠付き推計候補: 規模は観測の地方政府非市場現物移転17.157・社会福祉+公衆衛生17.552と整合(帰属主体は地方政府側の可能性)。受取先はHH(給与)・NFC(中間投入)・非現金CFCに分かれるが、機械配分のため実行しない。未同定: 実際の提供主体と配分",
        "SS_OTHへのGOV→SS移転12.357と内部移転の連結消去。非市場産出費用の追加現金支出化は禁止(CFC・帰属)。"],
       ["UNID->GOV", "other_revenue_unclassified_payer", oth, 13.930018416000024, "利子を除く政府のその他収入(販売・配当・その他移転・罰金等)", "OTHER_REVENUE",
        "直接同定: 性質別内訳(観測GFS: 販売6.059/その他移転3.987/配当2.758/準法人0.304/罰金0.148等)。支払主体は未同定(UNID維持)。2027年以降は同じ観測比率で既に性質分類済み。",
        "既存の税・利子(GOV→FIN 9.016、FIN→GOV 4.163)・CLR財産所得と重複しない(CLR→GOV行なし)。"]]
w(OUT, "Transaction_Nature_Map.csv", ["settlement", "model_item", "accrued_trn", "cash_trn", "economic_nature_found", "nature_code", "identification_status", "double_count_and_cash_notes"], nat)
# 5. candidate scenarios (bounds; not adopted; pure functions)
cashr = 104.77236864588545 / acc_gov
T_G = dict(id="G1", payer="GOV", payee="UNID", nature="UNCLASSIFIED_OUTLAY", accrued=acc_gov, cash=104.77236864588545, key=None)
T_S = dict(id="S1", payer="SS", payee="UNID", nature="UNCLASSIFIED_OUTLAY", accrued=nm, cash=14.918024725918006, key=None)
T_R = dict(id="R1", payer="UNID", payee="GOV", nature="OTHER_REVENUE", accrued=oth, cash=oth, key=None)
rs = nm / mk  # unused
ss_cash_r = 14.918024725918006 / nm
scn = []
K5 = ("GOV", "SS", "HH", "NFC", "UNID")
BASE = {"G1": G.deposit_effects([dict(payer="GOV", payee="UNID", accrued=acc_gov, cash=104.77236864588545)]), "S1": G.deposit_effects([dict(payer="SS", payee="UNID", accrued=nm, cash=14.918024725918006)]), "R1": G.deposit_effects([dict(payer="UNID", payee="GOV", accrued=oth, cash=oth)])}
def row(name, status, note, e, tid):
    b = BASE[tid]; return [name, status, note, tid] + [round(e.get(k, 0.0), 9) for k in K5] + [round(e.get(k, 0.0) - b.get(k, 0.0), 9) for k in K5] + [round(fsum(e.values()), 12)]
def eff(name, items, note, tid):
    scn.append(row(name, "NOT_ADOPTED(diagnostic bound)", note, G.deposit_effects(items), tid))
e0 = G.deposit_effects([dict(payer="GOV", payee="UNID", accrued=acc_gov, cash=104.77236864588545), dict(payer="SS", payee="UNID", accrued=nm, cash=14.918024725918006), dict(payer="UNID", payee="GOV", accrued=oth, cash=oth)])
scn.append(["S0_existing", "established(existing)", "3 settlements as booked (SS_OTH booked on SS side)", "ALL"] + [round(e0.get(k, 0.0), 9) for k in K5] + [0.0] * 5 + [round(fsum(e0.values()), 12)])
# S1 non-tax by nature, payer stays UNID
shares = {"SALES": og(72), "DIVIDEND": og(67) + og(68), "OTHER_TRANSFER": og(78), "PROPERTY_INCOME": og(69) + og(70), "FINE": og(143 - 143 + 77), "OTHER_REVENUE": og(81)}
tot = sum(shares.values()); parts = [dict(nature=k, payee="GOV", payer="UNID", accrued=oth * v / tot, cash=oth * v / tot, key="NT_" + k) for k, v in shares.items()]
r1 = G.split_txn(T_R, parts); eff("S1_nontax_by_nature", r1, "nature classification by observed FY2024 composition; payer stays UNID so deposits do not change", "R1")
# S2 SS_OTH in-kind: local-government production-cost nature (bound; mechanical shares, not executed)
lg = {"WAGE": obsd[86]["LOCAL"], "INTERMEDIATE": obsd[93]["LOCAL"], "CFC": obsd[94]["LOCAL"]}; lt = sum(lg.values())
parts = []; rem = 0.0
for k, v in lg.items():
    a = nm * v / lt; c = 0.0 if k == "CFC" else a * ss_cash_r; rem += (a * ss_cash_r if k == "CFC" else 0.0)
    parts.append(dict(nature=k, payee={"WAGE": "HH", "INTERMEDIATE": "NFC", "CFC": "UNID"}[k], payer="SS", accrued=a, cash=c, key="S2_" + k))
r2 = G.split_txn(T_S, parts, removed_cash=rem)
eff("S2_SS_OTH_by_local_cost_nature", r2, f"bound using local-government cost shares (wage {lg['WAGE']/lt:.3f}, goods {lg['INTERMEDIATE']/lt:.3f}, CFC {lg['CFC']/lt:.3f}); CFC cash {rem:.3f} removed on both sides; mechanical shares so NOT executed", "S1")
# S3a GOV outlay: regular-rule payroll to HH (replacing NFC->HH wage), supplies to NFC; cash at the anchor cash ratio
pc, sc_ = pay * cashr, sup * cashr
r3 = G.split_txn(T_G, [dict(nature="WAGE", payee="HH", accrued=pay, cash=pc, key="S3_pay"), dict(nature="INTERMEDIATE", payee="NFC", accrued=sup, cash=sc_, key="S3_sup"), dict(nature="UNCLASSIFIED_OUTLAY", payee="UNID", accrued=acc_gov - pay - sup, cash=104.77236864588545 - pc - sc_, key=None)])
e = G.deposit_effects(r3); e["HH"] -= pc; e["NFC"] += pc  # existing NFC->HH wage reduced by the same amount (government payroll separated from corporate wages)
scn.append(row("S3a_GOV_payroll_supplies_regular_rule", "NOT_ADOPTED(diagnostic bound)", f"payroll {pay:.3f}->HH (and existing NFC->HH wage reduced by the same cash), supplies {sup:.3f}->NFC at cash ratio {cashr:.4f}; 2027-rule amounts, approximate for 2026", e, "G1"))
# S3b excess as gross capital to NFC; S3c excess as CFC (non-cash) removed two-sided
ex_c = exc * cashr
r3b = G.split_txn(T_G, [dict(nature="CAPITAL_FORMATION", payee="NFC", accrued=exc, cash=ex_c, key="S3_cap"), dict(nature="UNCLASSIFIED_OUTLAY", payee="UNID", accrued=acc_gov - exc, cash=104.77236864588545 - ex_c, key=None)])
eff("S3b_excess_as_gross_capital_to_NFC", r3b, f"excess {exc:.3f} read as government capital outlays paid to NFC (demand remainder 240 must be reduced by the same amount to avoid double count)", "G1")
r3c = G.split_txn(T_G, [dict(nature="CFC", payee="UNID", accrued=exc, cash=0.0, key="S3_cfc"), dict(nature="UNCLASSIFIED_OUTLAY", payee="UNID", accrued=acc_gov - exc, cash=104.77236864588545 - ex_c, key=None)], removed_cash=ex_c)
eff("S3c_excess_as_CFC_noncash_removed", r3c, f"excess {exc:.3f} read as consumption of fixed capital: cash {ex_c:.3f} removed on both sides (GOV pays less, UNID receives less)", "G1")
w(OUT, "Scenario_Diagnostics.csv", ["scenario", "status", "description", "replaces_txn", "dep_GOV", "dep_SS", "dep_HH", "dep_NFC", "dep_UNID", "delta_vs_booked_GOV", "delta_vs_booked_SS", "delta_vs_booked_HH", "delta_vs_booked_NFC", "delta_vs_booked_UNID", "sum_of_scenario_effects"], scn)
# 6. correspondence 2026 -> 2027 and series UNID path
UC = C.rows(I, "inc", "Results/UNID_Counterparty.csv")
corr = [["2026", r["direction"], r["counterparty"], r["item"], r["amount"], r["basis"]] for r in UC if r["year"] == "2026" and r["stage"] == "closure" and r["basis"] == "accrued"] + [["2027", r["direction"], r["counterparty"], r["item"], r["amount"], r["basis"]] for r in UC if r["year"] == "2027" and r["stage"] == "closure" and r["basis"] == "accrued"]
w(OUT, "Correspondence_2026_2027_Items.csv", ["year", "direction", "counterparty", "item", "accrued_trn", "basis"], corr)
sp = []
for s in SERIES:
    R = {int(r["year"]): r for r in UA if r["series"] == s}
    sp.append([s, f(R[2026]["deposit_close"]), f(R[2027]["deposit_close"]), f(R[2035]["deposit_close"]), f(R[2055]["deposit_close"]), fsum(f(R[y]["cash_net"]) for y in range(2027, 2056)), f(R[2026]["deposit_close"]) / f(R[2055]["deposit_close"])])
w(OUT, "Series_UNID_Path.csv", ["series", "unid_deposit_2026", "unid_deposit_2027", "unid_deposit_2035", "unid_deposit_2055", "cum_cash_net_2027_2055", "ratio_2026_to_2055"], sp)
uni = [["actual payees of GOV->UNID 104.772 beyond social assistance 9.490 and abroad 0.697", "None", "accrual decomposition by payee not in fixed outputs; aggregate FY2024 observed natures only"], ["scope (central/local/SS) that bears the SS_OTH non-market in-kind provision", "None", "size matches local-government non-market in-kind 17.157 but the model books it as SS; not re-attributed"],
       ["payers of the 13.930 non-tax receipts", "None", "GFS gives nature, not payer sector"], ["wage/goods/CFC composition of non-market in-kind output for SS_OTH", "None", "only general/local cost shares; mechanical allocation not executed"],
       ["split of the 2026 excess 24.379 between capital outlays and CFC", "None", "observed GFCF 24.022 and CFC 21.786 both within 2.6 of the excess"], ["2027-2055 correspondence by payee for SQ-external series", "None", "only SQ regular-rule items are in fixed outputs; F/N3 share the same rule but item files are not delivered"]]
w(OUT, "Unidentified.csv", ["item", "status", "reason"], uni)
for r in rep: print(r[:6]); 
print("dep26", dep26, "shares", mdl_sh, NMK / IND_GG, NMK_SS / IND_SS, "exc", exc, GFCF, og(94), "obs_c", obs_c, "obs_nt", obs_nt, "oth", oth)
for r in scn: print(r)
for r in sp: print(r)
