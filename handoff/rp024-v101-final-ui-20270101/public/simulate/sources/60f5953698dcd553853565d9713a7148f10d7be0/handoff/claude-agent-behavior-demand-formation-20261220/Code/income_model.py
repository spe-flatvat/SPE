"""Common income formation / redistribution model. Sector accounts are computed from (a) the fixed nominal GDP and GFS flows of the B12-12 path and
(b) structural parameters read from observed FY2024 SNA tables (observed_loader). Policy-specific rates are NOT embedded: policy flows arrive as fixed GFS items or adapter transfers."""
import pandas as pd
from observed_loader import Obs

SECT = ("HH", "NFC", "FIN", "GOV", "SS", "NPISH", "ROW")

def build_params(obs):
    g = obs.get
    P = {}
    # --- GDP income side (2024a1 FY) ---
    for k, s in dict(gdp="国内総生産", comp="1.1雇用者報酬", os_net="1.2営業余剰・混合所得", cfc="1.3固定資本減耗", tprod="1.4生産・輸入品に課される税", subs="1.5(控除)補助金", disc="1.6統計上の不突合").items():
        P["gdp_" + k] = g("gdp_" + k, "2024a1_jp", "年度", s)
    P["gdp_Cpriv"] = g("gdp_Cpriv", "2024a1_jp", "年度", "1.7民間最終消費支出"); P["gdp_G"] = g("gdp_G", "2024a1_jp", "年度", "1.8政府最終消費支出")
    P["gdp_GFCF"] = g("gdp_GFCF", "2024a1_jp", "年度", "1.9総固定資本形成"); P["gdp_X"] = g("gdp_X", "2024a1_jp", "年度", "1.11財貨・サービスの輸出"); P["gdp_M"] = g("gdp_M", "2024a1_jp", "年度", "1.12(控除)財貨・サービスの輸入")
    P["gni_from_abroad"] = g("gni_from_abroad", "2024a1_jp", "年度", "(参考)海外からの所得"); P["gni_to_abroad"] = g("gni_to_abroad", "2024a1_jp", "年度", "(控除)海外に対する所得")
    # --- household (2024i5) ---
    h = "2024i5_jp"; s1, s2, s3, s4 = "年度（１）", "年度（２）", "年度（３）", "年度（４）a"
    P["HH_prop_pay"] = g("HH_prop_pay", h, s1, "1.1財産所得（支払）"); P["HH_prop_rec"] = g("HH_prop_rec", h, s1, "1.5財産所得（受取）")
    P["HH_os_net"] = g("HH_os_net", h, s1, "1.3営業余剰・混合所得（純）"); P["HH_comp"] = g("HH_comp", h, s1, "1.4雇用者報酬（受取）")
    P["HH_wages"] = g("HH_wages", h, s1, "（１）賃金・俸給"); P["HH_emp_soc"] = g("HH_emp_soc", h, s1, "（２）雇主の社会負担")
    P["HH_prim_net"] = g("HH_prim_net", h, s1, "1.2第１次所得バランス（純）"); P["HH_cfc"] = g("HH_cfc", h, s1, "（控除）固定資本減耗")
    P["HH_tax"] = g("HH_tax", h, s2, "2.1所得・富等に課される経常税"); P["HH_netsoc"] = g("HH_netsoc", h, s2, "2.2純社会負担（支払）")
    P["HH_hh_soc"] = g("HH_hh_soc", h, s2, "（３）家計の現実社会負担"); P["HH_hh_soc_add"] = g("HH_hh_soc_add", h, s2, "（４）家計の追加社会負担")
    P["HH_oth_pay"] = g("HH_oth_pay", h, s2, "2.3その他の経常移転（支払）"); P["HH_cash_ben"] = g("HH_cash_ben", h, s2, "2.6現物社会移転以外の社会給付（受取）")
    P["HH_oth_rec"] = g("HH_oth_rec", h, s2, "2.7その他の経常移転（受取）"); P["HH_disp"] = g("HH_disp", h, s2, "2.4可処分所得（純）")
    P["HH_inkind_nm"] = g("HH_inkind_nm", h, s3, "（１）現物社会移転（非市場産出）"); P["HH_inkind_mk"] = g("HH_inkind_mk", h, s3, "（２）現物社会移転（市場産出の購入）")
    P["HH_cons"] = g("HH_cons", h, s4, "4.1最終消費支出（個別消費支出）"); P["HH_sav"] = g("HH_sav", h, s4, "4.2貯蓄（純）"); P["HH_pens_adj"] = g("HH_pens_adj", h, s4, "4.4年金受給権の変動調整（受取）")
    # --- NFC (2024i2), FIN (i3), GG (i4), NPISH (i6) ---
    for sec, f in (("NFC", "2024i2_jp"), ("FIN", "2024i3_jp"), ("GG", "2024i4_jp"), ("NPISH", "2024i6_jp")):
        P[sec + "_prop_pay"] = g(sec + "_prop_pay", f, s1, "1.1財産所得（支払）")
    P["NFC_prop_rec"] = g("NFC_prop_rec", "2024i2_jp", s1, "1.4財産所得（受取）"); P["NFC_os_net"] = g("NFC_os_net", "2024i2_jp", s1, "1.3営業余剰（純）")
    P["NFC_tax"] = g("NFC_tax", "2024i2_jp", s2, "2.1所得・富等に課される経常税（支払）"); P["NFC_oth_pay"] = g("NFC_oth_pay", "2024i2_jp", s2, "2.3その他の経常移転（支払）"); P["NFC_oth_rec"] = g("NFC_oth_rec", "2024i2_jp", s2, "2.7その他の経常移転（受取）")
    P["NFC_sav"] = g("NFC_sav", "2024i2_jp", "年度（３）", "3.1貯蓄（純）"); P["NFC_disp"] = g("NFC_disp", "2024i2_jp", s2, "2.4可処分所得（純）")
    P["FIN_prop_rec"] = g("FIN_prop_rec", "2024i3_jp", s1, "1.4財産所得（受取）"); P["FIN_os_net"] = g("FIN_os_net", "2024i3_jp", s1, "1.3営業余剰（純）"); P["FIN_tax"] = g("FIN_tax", "2024i3_jp", s2, "2.1所得・富等に課される経常税（支払）")
    P["FIN_ben_pay"] = g("FIN_ben_pay", "2024i3_jp", s2, "2.2現物社会移転以外の社会給付（支払）"); P["FIN_netsoc_rec"] = g("FIN_netsoc_rec", "2024i3_jp", s2, "2.6純社会負担（受取）")
    P["FIN_oth_pay"] = g("FIN_oth_pay", "2024i3_jp", s2, "2.3その他の経常移転（支払）"); P["FIN_oth_rec"] = g("FIN_oth_rec", "2024i3_jp", s2, "2.7その他の経常移転（受取）")
    P["FIN_sav"] = g("FIN_sav", "2024i3_jp", "年度（３）", "3.2貯蓄（純）"); P["FIN_pens_adj"] = g("FIN_pens_adj", "2024i3_jp", "年度（３）", "3.1年金受給権の変動調整（支払）")
    P["GG_prop_rec"] = g("GG_prop_rec", "2024i4_jp", s1, "1.5財産所得（受取）"); P["GG_tprod"] = g("GG_tprod", "2024i4_jp", s1, "1.3生産・輸入品に課される税（受取）"); P["GG_subs"] = g("GG_subs", "2024i4_jp", s1, "1.4（控除）補助金（支払）")
    P["GG_cash_ben"] = g("GG_cash_ben", "2024i4_jp", s2, "2.1現物社会移転以外の社会給付（支払）"); P["GG_oth_pay"] = g("GG_oth_pay", "2024i4_jp", s2, "2.2その他の経常移転（支払）")
    P["GG_tax_rec"] = g("GG_tax_rec", "2024i4_jp", s2, "2.5所得・富等に課される経常税（受取）"); P["GG_netsoc_rec"] = g("GG_netsoc_rec", "2024i4_jp", s2, "2.6純社会負担（受取）"); P["GG_oth_rec"] = g("GG_oth_rec", "2024i4_jp", s2, "2.7その他の経常移転（受取）")
    P["GG_inkind_paid"] = g("GG_inkind_paid", "2024i4_jp", s3, "3.1現物社会移転（支払）"); P["GG_cons"] = g("GG_cons", "2024i4_jp", s4, "4.1最終消費支出"); P["GG_sav"] = g("GG_sav", "2024i4_jp", s4, "4.2貯蓄（純）")
    P["NPISH_prop_rec"] = g("NPISH_prop_rec", "2024i6_jp", s1, "1.3財産所得（受取）"); P["NPISH_ben_pay"] = g("NPISH_ben_pay", "2024i6_jp", s2, "2.1現物社会移転以外の社会給付（支払）"); P["NPISH_oth_rec"] = g("NPISH_oth_rec", "2024i6_jp", s2, "2.6その他の経常移転（受取）")
    P["NPISH_cons"] = g("NPISH_cons", "2024i6_jp", s4, "4.1最終消費支出（個別消費支出）"); P["NPISH_sav"] = g("NPISH_sav", "2024i6_jp", s4, "4.2貯蓄（純）")
    # --- capital accounts (c1..c5), sector GFCF/CFC/net lending, ROW (a4) ---
    for sec, f in (("NFC", "2024c1_jp"), ("FIN", "2024c2_jp"), ("GG", "2024c3_jp"), ("HH", "2024c4_jp"), ("NPISH", "2024c5_jp")):
        P[sec + "_GFCF"] = g(sec + "_GFCF", f, "年度（１）資本", "1.1総固定資本形成"); P[sec + "_CFC"] = g(sec + "_CFC", f, "年度（１）資本", "1.2（控除）固定資本減耗")
        P[sec + "_NL"] = g(sec + "_NL", f, "年度（１）資本", "純貸出(+)／純借入(-)((")
    P["ROW_NL"] = g("ROW_NL", "2024a4_jp", "年度（３）金融", "7.2純貸出(+)／純借入(-)")
    P["ROW_prop_pay"] = g("ROW_prop_pay", "2024a4_jp", "年度（１）経常", "5.3財産所得（支払）"); P["ROW_prop_rec"] = g("ROW_prop_rec", "2024a4_jp", "年度（１）経常", "5.8財産所得（受取）")
    P["ROW_oth_pay"] = g("ROW_oth_pay", "2024a4_jp", "年度（１）経常", "5.4その他の経常移転（支払）"); P["ROW_oth_rec"] = g("ROW_oth_rec", "2024a4_jp", "年度（１）経常", "5.9その他の経常移転（受取）")
    return P

def identities(P):
    """Observed-data identities (FY2024). Returns list of (name, lhs, rhs)."""
    out = []
    out.append(("GDP income side = comp + net OS/mixed + CFC + (taxes - subsidies) + discrepancy", P["gdp_gdp"], P["gdp_comp"] + P["gdp_os_net"] + P["gdp_cfc"] + P["gdp_tprod"] - P["gdp_subs"] + P["gdp_disc"]))
    out.append(("GDP expenditure side = C + G + GFCF + inventories(~0) + X - M", P["gdp_gdp"], P["gdp_Cpriv"] + P["gdp_G"] + P["gdp_GFCF"] + P["gdp_X"] - P["gdp_M"]))
    out.append(("HH primary balance = comp + net OS + property rec - property pay", P["HH_prim_net"], P["HH_comp"] + P["HH_os_net"] + P["HH_prop_rec"] - P["HH_prop_pay"]))
    out.append(("HH disposable = primary - tax - net soc. contr. - other pay + cash benefits + other rec", P["HH_disp"], P["HH_prim_net"] - P["HH_tax"] - P["HH_netsoc"] - P["HH_oth_pay"] + P["HH_cash_ben"] + P["HH_oth_rec"]))
    out.append(("HH saving = disposable + pension adj - consumption", P["HH_sav"], P["HH_disp"] + P["HH_pens_adj"] - P["HH_cons"]))
    out.append(("Net OS by sector sums to GDP-side net OS/mixed", P["gdp_os_net"], P["HH_os_net"] + P["NFC_os_net"] + P["FIN_os_net"]))
    out.append(("Production taxes: GG receipt = GDP-side taxes", P["gdp_tprod"], P["GG_tprod"]))
    out.append(("Private consumption = HH + NPISH final consumption", P["gdp_Cpriv"], P["HH_cons"] + P["NPISH_cons"]))
    out.append(("GFCF by sector sums to GDP GFCF (HH+NFC+FIN+GG+NPISH)", P["gdp_GFCF"], sum(P[s + "_GFCF"] for s in ("HH", "NFC", "FIN", "GG", "NPISH"))))
    out.append(("CFC by sector sums to GDP-side CFC", P["gdp_cfc"], sum(P[s + "_CFC"] for s in ("HH", "NFC", "FIN", "GG", "NPISH"))))
    nl = sum(P[s + "_NL"] for s in ("HH", "NFC", "FIN", "GG", "NPISH")); out.append(("Sector net lending + ROW = -statistical discrepancy", nl + P["ROW_NL"], -P["gdp_disc"]))
    out.append(("Net primary income from abroad = GNI abroad receipts - payments", P["gni_from_abroad"] - P["gni_to_abroad"], P["ROW_prop_pay"] - P["ROW_prop_rec"]))
    return out
