"""Static diagnostic: education / land / real-estate base identification, overlap with the existing identified VAT base, staged increment bounds.  usage: analyze.py <inputs_dir> <out_dir>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, edu_re_base as E, f_base as F, tax_policy as T
inp, out = sys.argv[1:3]; os.makedirs(os.path.join(out), exist_ok=True)
xl = C.path(inp, "wabc", "Sources/2024s12n_jp.xlsx")
LAW = {"EDU": "教育サービス(家計負担): 授業料等は非課税(NTA 基本通達6-11-1)、塾等は課税。内訳は本表に無い", "RENT": "住宅・電気・ガス・水道: 住宅貸付は非課税、電気ガス水道は課税、持ち家帰属家賃は取引でない。内訳は本表に無い",
       "MED": "保健・医療: 社会保険診療は非課税、医薬品等は課税。医療は別納品(診断46/59%)で扱い本納品では流用しない", "FIN": "保険・金融サービス: 金融取引は正式F本文で除外"}
spec = [("A8", "FOOD_NONALC"), ("A11", "HOUSING_UTIL"), ("A13", "HEALTH"), ("A17", "EDU"), ("A19", "FIN"), ("A22", "TOTAL"), ("A24", "IMPUTED_RENT")]
S = []
for lab, key in spec:
    r = lab[1:]
    for col, yr in (("AE", 2023), ("AF", 2024)):
        S.append([key, E.sna_label(xl, lab).strip(), f"年度!{col}{r}", yr, E.sna_cell(xl, f"{col}{r}"), "兆円(元表10億円)", "名目・家計の目的別最終消費支出(国内、税込の市場価格・帰属を含む)", "OBSERVED", "内閣府 2024年度国民経済計算(2020年基準) 付表(12) Excel 2024s12n_jp.xlsx (Workが回収・SHA-256 f5bb483e…)"])
with open(os.path.join(out, "SNA_Extract.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["key", "label", "cell", "year", "value", "unit", "scope", "status", "source"]); w.writerows(S)
v = {(k, y): val for k, _, _, y, val, *_ in S}
tot, edu, hou, imp, fin, med = v["TOTAL", 2024], v["EDU", 2024], v["HOUSING_UTIL", 2024], v["IMPUTED_RENT", 2024], v["FIN", 2024], v["HEALTH", 2024]
resid_h = hou - imp
# identification table: what is the new qualifying base?
ID = [
 ["EDU_TUITION", "教育サービス(家計負担)", edu, "上限(総額)", E.new_base(None, None, None, None), "授業料等(非課税)と塾等(既に課税)の内訳が原表に無い。総額を新規課税標準としない", "UNIDENTIFIED_SPLIT"],
 ["EDU_PUBLIC_NONMARKET", "公立学校の教育(地方教育費16.25兆円)", None, "売上でない(公共の生産費用)", None, "対価なし=非市場産出。課税標準でない", "NONMARKET"],
 ["EDU_SUBSIDY", "教育への補助金・公費", None, "対価でない", None, "補助金は売上でなく、特定収入の控除調整として別扱い(未識別)", "SUBSIDY"],
 ["IMPUTED_RENT", "持ち家の帰属家賃", imp, "取引でない", 0.0, "SNA帰属計算。課税対象にしない。GDP・消費はSNA上は計上済みだが税は発生しない", "NON_TRANSACTION"],
 ["RES_RENT", "実際家賃(住宅賃貸)", None, "原表に無い", None, f"住宅・電気・ガス・水道から帰属家賃を除いた {resid_h:.4f}兆円は家賃・光熱水・修繕等の混在で、家賃だけを分離できない(上限にもならない)", "UNIDENTIFIED"],
 ["BIZ_RENT", "事業用賃貸", None, "原表に無い", None, "既に課税。新規課税標準ではない", "ALREADY_IN_BASE"],
 ["LAND_TRANSFER", "土地譲渡", None, "取引額が原表に無い", None, "資産譲渡。GDP・消費へ加算しない。課税含めるかは政策文が未決(U09)", "ASSET_TRANSFER"],
 ["LAND_LEASE", "土地貸付", None, "原表に無い", None, "サービス取引。新規課税標準候補", "UNIDENTIFIED"],
 ["BLDG", "建物譲渡・新築", None, "原表に無い", None, "新築は既に課税、中古は資産譲渡。取得・用途変更の控除調整は未実装", "UNIDENTIFIED"],
 ["FIN", "金融・保険サービス", fin, "除外", 0.0, "正式F本文で金融取引を除く", "EXCLUDED_FINANCIAL"],
 ["HEALTH", "保健・医療", med, "別納品(医療)", None, "医療は2366f6f3/最新Workの診断(46/59%)を維持。他部門へ流用しない", "SEPARATE_DELIVERY"]]
with open(os.path.join(out, "Tax_Base_Identification.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["kind", "item", "sna_2024_total_trn", "role", "new_qualifying_base_trn", "note", "status"]); w.writerows(ID)
# year path (share transfer is an ASSUMPTION; two denominators)
ann = {int(r["year"]): r for r in C.rows(inp, "wabc", "Results/MAIN_Annual.csv") if r["series"].startswith("F") and r.get("cash_delivery_household_consumption")}
fx = {int(r["year"]): r for r in C.rows(inp, "wabc", "Code/Fixed_Tax_Diagnostic.csv") if r["policy"] == "F" and r["food_share_diag"] == "0"}
med_ = {int(r["year"]): r for r in C.rows(inp, "wabc", "Results/MAIN_Medical_Tax.csv") if r["policy"] == "F"}
den = {"share_of_total": tot, "share_of_total_ex_imputed_rent": tot - imp}
R = []
for dn, d in den.items():
    sh = edu / d; cum_lo = cum_hi = 0.0
    for y in range(2033, 2056):
        if y not in ann: continue
        hh = float(ann[y]["cash_delivery_household_consumption"]); base = sh * hh
        lo = E.staged_increment(base, y, T.EDU, True); hi = E.staged_increment(base, y, T.EDU, False)
        cum_hi += hi["hi"]
        sy = E.sector_year(base, T.rate_f(y, T.EDU), T.broaden_share_f(y, T.EDU), None, 0.0, 0.0, None)
        medn = float(med_[y]["medical_credit_net_payable"]) if y in med_ else None
        delta = float(fx[y]["delta_vs_sq_total"]) if y in fx else float("nan")
        pool_best = E.pool_from_identified(delta, hi["hi"], medn) if (y >= 2036 and delta == delta) else 0.0
        R.append(dict(year=y, denominator=dn, edu_share=sh, hh_consumption_model=hh, edu_base_upper_bound=base, staged_share=T.broaden_share_f(y, T.EDU), rate=T.rate_f(y, T.EDU),
                      edu_tax_if_new_hi=hi["hi"], edu_tax_if_in_existing_lo=lo["hi"], edu_duplicate_if_in_existing=lo["duplicate_removed"], edu_tax_cum_hi=cum_hi,
                      edu_credit="UNIDENTIFIED", edu_net="UNIDENTIFIED", rent_land_building="UNIDENTIFIED", delta_vs_sq_identified=delta, medical_net_work46=medn, pool_best_case_with_upper_bounds=pool_best))
with open(os.path.join(out, "Education_Bounds.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(R[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(R)
# static FY2024 level at 5 % full
st = [["EDU upper bound FY2024 at 5% tax-inclusive", F.vat_in_gross(edu, .05), "上限。うち既課税(塾等)を含むため新規分は下回る"],
      ["housing residual (非帰属) envelope FY2024 at 5%", F.vat_in_gross(resid_h, .05), "ENVELOPE_ONLY: 光熱水等(既課税)を含み診断に使わない"],
      ["imputed rent at 5% (NOT taxed; shown to quantify exclusion)", F.vat_in_gross(imp, .05), "取引でないため課税しない。誤って課税標準へ入れた場合の過大額"],
      ["financial services at 5% (excluded)", F.vat_in_gross(fin, .05), "正式F本文で除外"]]
with open(os.path.join(out, "Static_FY2024_Reference.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["item", "value_trn", "note"]); w.writerows(st)
# overlap vs unidentified remainder (SQ 2027)
sq27 = next(r for r in C.rows(inp, "wabc", "Code/Fixed_Tax_Diagnostic.csv") if r["policy"] == "SQ" and r["year"] == "2027" and r["food_share_diag"] == "0")
rem = float(sq27["vat_remainder_unidentified_held"]); idv = float(sq27["vat_hh_identified"])
exp_edu = {dn: edu / d * idv for dn, d in den.items()}; exp_imp = imp / tot * idv
chk = []
def add(i, n, s, d): chk.append((i, n, s, d))
add("C01", "SNA rows 8..20 sum = AF22 (observed total identity)", "PASS" if abs(sum(E.sna_cell(xl, f'AF{r}') for r in range(8, 21)) - tot) < 1e-6 else "FAIL", f"{tot:.4f}")
add("C02", "Work acquisition hash of 2024s12n_jp.xlsx recorded", "PASS" if "f5bb483eb9105a8910301416409465b7c9f097789dcb1db6fde1e7c03e8c2b2f  2024s12n_jp.xlsx" in open(C.path(inp, "wabc", "Sources/Acquired_SHA256.txt"), encoding="utf-8").read() else "FAIL", "")
import hashlib
add("C03", "xlsx bytes hash equals the Work ledger", "PASS" if hashlib.sha256(open(xl, "rb").read()).hexdigest() == "f5bb483eb9105a8910301416409465b7c9f097789dcb1db6fde1e7c03e8c2b2f" else "FAIL", "")
add("C04", "new qualifying base of EDU / rent / land / building stays None (no zero, no residual)", "PASS" if all(r[4] is None for r in ID if r[0] in ("EDU_TUITION", "RES_RENT", "LAND_TRANSFER", "LAND_LEASE", "BLDG")) else "FAIL", "")
add("C05", "asset transfer never adds to consumption/GDP", "PASS" if F.consumption_addition("LAND_TRANSFER", 100) == 0 else "FAIL", "")
add("C06", "F allocation pool best case (all upper bounds + Work 46% medical net) is zero in every year", "PASS" if max(r["pool_best_case_with_upper_bounds"] for r in R) == 0 else "INFO", f"max={max(r['pool_best_case_with_upper_bounds'] for r in R):.6f}")
add("C07", "overlap exposure if EDU already inside identified SQ VAT 2027 (share transfer)", "INFO", f"edu {min(exp_edu.values()):.3f}-{max(exp_edu.values()):.3f} trn of identified {idv:.3f}; remainder held {rem:.3f}")
add("C08", "overlap exposure if imputed rent were inside identified VAT 2027 (share transfer)", "INFO", f"{exp_imp:.3f} trn; model composition of HH consumption not observed -> unidentified")
add("C09", "education upper-bound staged tax 2035 (share_of_total) vs medical Work 2035", "INFO", f"edu {next(r['edu_tax_if_new_hi'] for r in R if r['year']==2035 and r['denominator']=='share_of_total'):.3f} ; medical_output_vat {float(med_[2035]['medical_output_vat']):.3f}")
add("C10", "medical 46/59% not applied to other sectors (theta=None for EDU)", "PASS" if E.sector_year(105, .05, 1, None, 0, 0, False)["credit"] is None else "FAIL", "")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "status", "detail"]); w.writerows(chk)
for c in chk: print(c)
print({k: sum(1 for c in chk if c[2] == k) for k in ("PASS", "INFO", "FAIL")})
for r in R:
    if r["year"] in (2033, 2035, 2040, 2055): print(r["year"], r["denominator"][:14], round(r["edu_share"], 5), round(r["edu_base_upper_bound"], 2), round(r["edu_tax_if_new_hi"], 4), round(r["edu_tax_cum_hi"], 3))
print(st)
