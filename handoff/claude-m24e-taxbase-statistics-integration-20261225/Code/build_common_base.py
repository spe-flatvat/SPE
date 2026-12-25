"""Build the common-base candidate table and the crosswalk directly from the M24d originals (io2020.xlsx).  Usage: build_common_base.py M24D_DIR OUT_DATA_DIR
Household column 721100 at purchaser prices; taxable input shares from the producing columns.  Nothing is scaled or adjusted to a tax revenue."""
import csv, math, sys, openpyxl
src, out = sys.argv[1:3]
ws = openpyxl.load_workbook(src + "/Original/io2020.xlsx", read_only=True, data_only=True).active
R = [r for r in ws.iter_rows(min_row=3, max_col=16, values_only=True)]
hh, hr = {}, {}
for i, r in enumerate(R, 3):
    if r[1] == "721100": hh[r[0]] = hh.get(r[0], 0.0) + float(r[15] or 0); hr.setdefault(r[0], i)   # special-code rows (scrap, by-products, margins) share a row code
prod = [k for k in hh if k[:2] < "70"]
total, imputed = hh["7000000"], hh["5531011"]
detail = math.fsum(hh[k] for k in prod)
assert abs(detail - total) < 1.0, (detail, total)
den = total - imputed
# taxable intermediate inputs of a producing column: all purchases except FISIM, insurance, dwelling rents, school education, medical/social/care, public administration
def exempt(row): return row in ("5311011", "5311012", "6311011", "6311021") or row[:4] in ("5312", "5521", "5531", "6411", "6431", "6441", "6111")
def theta(col):
    tax = math.fsum(float(r[15] or 0) for r in R if r[1] == col and r[0][:2] < "70" and not exempt(r[0]))
    o = [float(r[3]) for r in R if r[1] == col and r[0] == "9700000"][0]
    return tax, o
t = {c: theta(c) for c in ("631101", "631102", "552101", "641101", "641102", "641103", "641104", "641105")}
sh = lambda c: t[c][0] / t[c][1]
edu = hh["6311011"] + hh["6311021"]; th_edu = (hh["6311011"] * sh("631101") + hh["6311021"] * sh("631102")) / edu
fin = hh["5311011"] + hh["5311012"] + hh["5312011"] + hh["5312021"]
cell = lambda *k: "io2020.xlsx Sheet1!" + "+".join("P%d" % hr[x] for x in k)
dsrc = cell("7000000") + " - P%d (household consumption less owner-imputed rent)" % hr["5531011"]
rows = [("EDU", edu, cell("6311011", "6311021"), th_edu, "columns 631101,631102; taxable intermediate purchases/output, weighted by household purchases; no capital goods",
         "school education purchased by households, public and private; cram schools (6799031) and school meals are other rows and stay taxed; part of miscellaneous-school fees may be taxable; no contract-level tax status"),
        ("RENT", hh["5521011"], cell("5521011"), sh("552101"), "column 552101; taxable intermediate purchases/output; no capital goods (construction excluded)",
         "dwelling rent actually paid; owner-imputed rent and real-estate leasing (business use) are other rows; short lets, mixed use and landlord tax status not separated"),
        ("FIN", fin, cell("5311011", "5311012", "5312011", "5312021"), 0.0, "not used: FIN is exempt in every policy",
         "FISIM and insurance services; FISIM is imputed and never a cash tax base; explicit fees (5311013,5311014: 3.5342 trn) stay in the standard part because their taxable share is unidentified")]
with open(out + "/Common_Base_Input_IO2020_M24e.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow("class,numerator_trn,numerator_source,denominator_trn,denominator_source,period,unit,status,overlap_removed,taxable_input_share,input_share_source,scope_note".split(","))
    for k, v, s, th, ts, n in rows: w.writerow([k, round(v / 1000, 7), s, round(den / 1000, 7), dsrc, "CY2020", "trn_nominal", "STAT_CLASS_CANDIDATE", "BY_STATISTICAL_CLASS", round(th, 8), ts, n])
groups = [("EDU 学校教育（国公立・私立）", ["6311011", "6311021"], "共通分離候補（非課税の可能性が高い統計分類）"), ("塾・予備校等 個人教授業", ["6799031"], "標準ベースに残す（既課税）"), ("学校給食", ["6311031", "6311041"], "標準・食品ベースに残す（課税区分未識別）"),
          ("RENT 住宅賃貸料", ["5521011"], "共通分離候補"), ("持ち家帰属家賃", ["5531011"], "分母から除外（非取引）"), ("不動産賃貸業（事業用等）", ["5511021"], "標準ベースに残す（既課税）"), ("不動産仲介・管理", ["5511011"], "標準ベースに残す（既課税）。土地譲渡ではない"),
          ("FIN FISIM", ["5311011", "5311012"], "共通分離候補（帰属計算、現金課税対価ではない）"), ("FIN 生命・損害保険", ["5312011", "5312021"], "共通分離候補"), ("金融 手数料", ["5311013", "5311014"], "標準ベースに残す（課税割合未識別）"),
          ("医療 5分類（自己負担・自費）", ["6411011", "6411021", "6411031", "6411041", "6411051"], "未分離：保険診療と自由診療を分けられない（限定STOP）"), ("介護", ["6441011", "6441021"], "未分離：依頼対象外の非課税候補（参考）"), ("社会福祉・保育", ["6431021", "6431031", "6431041", "6431051"], "未分離：同上（参考）")]
with open(out + "/IO2020_Household_Class_Crosswalk_M24e.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["class", "io_rows", "household_purchases_trn", "share_of_consumption_ex_imputed_rent", "treatment", "cells"])
    for n, ks, tr in groups: v = math.fsum(hh[k] for k in ks); w.writerow([n, "+".join(ks), round(v / 1000, 4), "" if ks == ["5531011"] else round(v / den, 6), tr, cell(*ks)])
    w.writerow(["家計消費支出 計", "7000000", round(total / 1000, 4), "", "帰属家賃込み", cell("7000000")]); w.writerow(["分母（帰属家賃除く）", "7000000-5531011", round(den / 1000, 4), 1, "全政策共通の分母", dsrc])
med = ("641101", "641102", "641103", "641104", "641105")
with open(out + "/IO2020_Taxable_Input_Shares_M24e.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["producing_column", "taxable_intermediate_bn", "output_bn", "share"])
    for c, (a, b) in t.items(): w.writerow([c, round(a, 1), b, round(a / b, 6)])
    a, b = math.fsum(t[c][0] for c in med), math.fsum(t[c][1] for c in med); w.writerow(["medical 5 columns", round(a, 1), round(b, 1), round(a / b, 6)])
for k, v, *_ in rows: print(k, v / 1000, v / den)
print("den", den, "sum shares", math.fsum(x[1] for x in rows) / den, "medical theta", a / b)
