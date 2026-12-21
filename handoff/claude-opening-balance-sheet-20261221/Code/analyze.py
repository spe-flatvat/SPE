"""Opening balance sheet diagnostics from fixed inputs only (no policy-series recompute).  Static arithmetic; not causal."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, opening_bs as O
I, OUT = sys.argv[1], sys.argv[2]
def w(name, hdr, rows_):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        c = csv.writer(fh, lineterminator="\n"); c.writerow(hdr); c.writerows(rows_)
BS = C.rows(I, "bs", "Results/Balance_Sheets.csv"); BS2 = C.rows(I, "bs2", "Results/E1/Balance_Sheets.csv")
SJ = C.rows(I, "sna", "Data/Extracted/sjlong.csv")
SECMAP = {"HH": "9 家計", "NFC": "6 民間非金融", "FIN": "2 金融機関", "GG": "8 一般政府", "ROW": "10 海外", "BOJ": "11 中央銀行", "DTI": "12 預金取扱"}
PER = "2025FY"   # fiscal-year end 2026-03-31 = model opening date
obs = {}
for r in SJ:
    if r["account_kind"] != "STOCK" or r["period"] != PER or r["value"] == "": continue
    for k, p in SECMAP.items():
        if r["sector"].startswith(p) and "金融資産・負債残高" in r["sector"]:
            obs[(k, r["item"])] = (C.num(r["value"]) / 1e4, r["cell"], r["sheet"])
def ob(sec, item): return obs.get((sec, item), (None, None, None))
w("Observed_2025FY_Sector_Instrument.csv", ["sector", "item", "value_trn_jpy", "cell", "sheet", "unit", "period", "period_basis"], [[k[0], k[1], v[0], v[1], v[2], "JPY_100_MILLION->trn", PER, "FY_END(2026-03-31)"] for k, v in sorted(obs.items())])
def f(x): return float(x) if x not in ("", None) else None
M = {}
for r in BS:
    if r["year"] == "2026": M[(r["sector"], r["instrument"])] = dict(o_a=f(r["open_asset"]), o_l=f(r["open_liability"]), c_a=f(r["close_asset"]), c_l=f(r["close_liability"]))
ident = all(a[k] == b[k] for a, b in zip(BS, BS2) if a["year"] == "2026" for k in a)
ident27 = all(a[k] == b[k] for a, b in zip(BS, BS2) if a["year"] == "2027" for k in a)
# 1. model rows and evidence-based mapping (value matches computed from cells)
def hh_other(): return ob("HH", "Z/A | 金融資産残高合計")[0] - ob("HH", "A/A | 現金・預金")[0] - ob("HH", "Db/A | 国債・財投債")[0] - ob("HH", "F/A | 保険・年金・定型保証")[0]
def nfc_other(): return ob("NFC", "Z/A | 金融資産残高合計")[0] - ob("NFC", "A/A | 現金・預金")[0] - ob("NFC", "Db/A | 国債・財投債")[0]
mv = lambda s, i, k: M[(s, i)][k]
SPEC = [("HH", "DEP", "asset", "OBSERVED_DIRECT", ["HH A/A 現金・預金"], ob("HH", "A/A | 現金・預金")[0]),
        ("HH", "LOAN", "liability", "OBSERVED_DIRECT_BOUNDARY_NOTE", ["HH X/L 金融負債残高合計(貸出に限らず全負債)"], ob("HH", "X/L | 金融負債残高合計")[0]),
        ("HH", "BOND", "asset", "OBSERVED_DIRECT_BOUNDARY_NOTE", ["HH Db/A 国債・財投債のみ(債務証券全体35.563ではない)"], ob("HH", "Db/A | 国債・財投債")[0]),
        ("HH", "FUND", "asset", "OBSERVED_DIRECT", ["HH F/A 保険・年金・定型保証"], ob("HH", "F/A | 保険・年金・定型保証")[0]),
        ("HH", "OTHER", "asset", "DERIVED_FROM_OBSERVED", ["HH Z/A - A/A - Db/A - F/A"], hh_other()),
        ("NFC", "DEP", "asset", "OBSERVED_DIRECT", ["NFC A/A 現金・預金"], ob("NFC", "A/A | 現金・預金")[0]),
        ("NFC", "LOAN", "liability", "OBSERVED_DIRECT", ["NFC C/L 貸出"], ob("NFC", "C/L | 貸出")[0]),
        ("NFC", "BOND", "asset", "OBSERVED_DIRECT_BOUNDARY_NOTE", ["NFC Db/A 国債・財投債のみ"], ob("NFC", "Db/A | 国債・財投債")[0]),
        ("NFC", "OTHER", "asset", "DERIVED_FROM_OBSERVED", ["NFC Z/A - A/A - Db/A"], nfc_other()),
        ("FIN", "FUND", "liability", "MODEL_PAIR_OF_HH_FUND", ["= HH F/A (観測FIN F/L 580.257は全保有者分で別物)"], ob("HH", "F/A | 保険・年金・定型保証")[0]),
        ("FIN", "LOAN", "asset", "DERIVED_INTERNAL_PAIR", ["= HH負債 + NFC貸出(観測FIN C/A 1886.247は全借手分)"], ob("HH", "X/L | 金融負債残高合計")[0] + ob("NFC", "C/L | 貸出")[0]),
        ("FIN", "DEP", "liability", "DERIVED_INTERNAL_PAIR", ["= HH預金 + NFC預金 + ROW預金(モデル値12.0506)；観測FIN A/L 2329.642は全保有者分"], ob("HH", "A/A | 現金・預金")[0] + ob("NFC", "A/A | 現金・預金")[0] + mv("ROW", "DEP", "o_a")),
        ("FIN", "BOND", "asset", "RESIDUAL_BY_CONSTRUCTION", ["= GOV債 + SS債 - HH Db - NFC Db(残差。観測保有ではない)"], mv("GOV", "BOND", "o_l") + mv("SS", "BOND", "o_l") - ob("HH", "Db/A | 国債・財投債")[0] - ob("NFC", "Db/A | 国債・財投債")[0]),
        ("GOV", "BOND", "liability", "MODEL_FIXED_GFS", ["モデル固定の中央+地方債務(観測GG D/L+C/L=1280.819、国債・財投債933.812とは別境界)"], None),
        ("SS", "BOND", "liability", "MODEL_FIXED_GFS", ["モデル固定の社保負債"], None),
        ("GOV", "OTHER", "asset", "MODEL_FIXED_GFS", ["モデル固定の中央+地方資産(SNA2024CY GG金融資産と別時点・別境界)"], None),
        ("SS", "OTHER", "asset", "MODEL_FIXED_GFS", ["モデル固定の社保資産"], None),
        ("FIN", "OTHER", "asset", "MODEL_BALANCING_UNIDENTIFIED", ["観測対応なし(調整項目)"], None),
        ("ROW", "DEP", "asset", "MODEL_UNIDENTIFIED", ["観測対応なし(モデル値12.0506、2026年中に0へ)"], None)]
rows1 = []; rows_ev = []
for s, i, side, cls, desc, expect in SPEC:
    k = "o_a" if side == "asset" else "o_l"; mval = M[(s, i)][k]
    d = None if expect is None else mval - expect
    st = cls if expect is None else ("MATCH" if abs(d) < 6e-5 else "MISMATCH")
    rows_ev.append([s, i, side, mval, expect, d, cls, st, "; ".join(desc)])
w("Mapping_Evidence.csv", ["sector", "instrument", "side", "model_open_2026", "observed_or_derived_value", "difference", "class", "status", "basis"], rows_ev)
rows_m = []
for (s, i), v in sorted(M.items()): rows_m.append([s, i, v["o_a"], v["o_l"], v["c_a"], v["c_l"]])
w("Model_Opening_BS.csv", ["sector", "instrument", "open2026_asset", "open2026_liability", "open2027_asset(=close2026)", "open2027_liability"], rows_m)
# 2. counterpart gaps
def bsd(which):
    return {(s, i): ((v["o_a"], v["o_l"]) if which == "o" else (v["c_a"], v["c_l"])) for (s, i), v in M.items()}
gaps = []
for lab, which in (("open2026", "o"), ("open2027", "c")):
    b = bsd(which)
    for i in ("DEP", "LOAN", "BOND", "FUND", "OTHER"):
        gaps.append([lab, i, O.counterpart_gap(b, i), sum(v[0] for (s, j), v in b.items() if j == i), sum(v[1] for (s, j), v in b.items() if j == i)])
    n = O.sector_net(b)
    for s, x in sorted(n.items()): gaps.append([lab, "NET_FINANCIAL_" + s, x, "", ""])
w("Counterpart_Gaps_And_Net.csv", ["date", "instrument_or_net", "gap_or_net", "sum_asset", "sum_liability"], gaps)
# 3. observed deposit boundary (holders vs issuers) 2025FY
dep_h = {k: ob(k, "A/A | 現金・預金")[0] for k in ("HH", "NFC", "GG", "DTI")}
dep_obs = [["HH_deposit_asset", ob("HH", "A/A | 現金・預金")[0], ob("HH", "A/A | 現金・預金")[1]], ["NFC_deposit_asset", ob("NFC", "A/A | 現金・預金")[0], ob("NFC", "A/A | 現金・預金")[1]],
           ["GG_deposit_asset", ob("GG", "A/A | 現金・預金")[0], ob("GG", "A/A | 現金・預金")[1]], ["FIN_deposit_liability_all_holders", ob("FIN", "A/L | 現金・預金")[0], ob("FIN", "A/L | 現金・預金")[1]],
           ["BOJ_cash_deposit_liability", ob("BOJ", "A/L | 現金・預金")[0], ob("BOJ", "A/L | 現金・預金")[1]],
           ["model_FIN_DEP_liability_open2026", M[("FIN", "DEP")]["o_l"], "model"], ["model_FIN_DEP_liability_close2026", M[("FIN", "DEP")]["c_l"], "model"],
           ["observed_FIN_liability_minus_model_open2026", ob("FIN", "A/L | 現金・預金")[0] - M[("FIN", "DEP")]["o_l"], "difference = deposits of holders outside the model (GG, public NFC, FIN-internal, ROW etc.), not an asset to add"]]
w("Observed_Deposit_Boundary.csv", ["item", "value_trn_jpy", "cell_or_note"], dep_obs)
# 4. GG deposits and UNID overlap; branch diagnostics at 2027 opening
gg_obs = ob("GG", "A/A | 現金・預金")[0]
gg_model = M[("GOV", "DEP")]["c_a"] + M[("SS", "DEP")]["c_a"]; unid = M[("UNID", "DEP")]["c_a"]
b27 = bsd("c"); evid = dict(key="BOJ_FoF_2025FY_GG_J6", period="2026-03-31", boundary="HH_NFC_FIN", source="sjlong.csv sheet35 J6 (2025FY end)")
dif = gg_obs - gg_model
br = []
def effect(b0, b1): 
    n0, n1 = O.sector_net(b0), O.sector_net(b1); return {s: n1[s] - n0[s] for s in n1 if n0.get(s) is not None and n1[s] is not None}
br.append(["D0_OFF_existing", "established", "existing 2027 opening kept", 0.0, 0.0, "", "", "no change"])
mm = {k: ("%.4f" % v) for k, v in {}.items()}
# D1: replacement by observed identified pairs at the same date: no-op check
d1 = max(abs(r[5]) for r in rows_ev if r[7] in ("MATCH", "MISMATCH") and r[0] in ("HH", "NFC") and r[1] in ("DEP", "LOAN", "BOND", "FUND"))
br.append(["D1_observed_pair_replacement_HH_NFC", "established(no-op)", "HH/NFC DEP, LOAN, BOND, FUND equal the 2025FY observed cells at 2026 opening", d1, 0.0, "", "", "difference 0 within rounding: replacement changes nothing"])
# D2: candidate - add GG observed deposits with FIN liability
b0 = b27
b1 = dict(b0); 
b1 = O.add_unrecorded({k: (v[0], v[1]) for k, v in b0.items()}, "GOV", "DEP", dif, "FIN", evid)
e2 = effect({k: (v[0], v[1]) for k, v in b0.items()}, {k: (v[0], v[1]) for k, v in b1.items()})
br.append(["D2_candidate_GG_deposit_to_observed", "NOT_ESTABLISHED(candidate arithmetic only)", f"GOV+SS deposits {gg_model:.4f} -> observed {gg_obs:.4f}; FIN liability +{dif:.4f}", dif, O.counterpart_gap(b1, "DEP"), "GOV net %+.4f; FIN net %+.4f" % (e2.get("GOV", 0), e2.get("FIN", 0)), "overlap with model UNID deposit %.4f (2026 base-year residual) unresolved; split central/local/SS only 2024CY; no free funds" % unid, "hold for native use"])
br.append(["D3_candidate_UNID_to_GG_reclassification", "NOT_ESTABLISHED(no evidence of origin)", f"UNID deposit {unid:.4f} vs observed GG deposit gap {dif:.4f}", unid - dif, 0.0, "", "proximity of amounts is not evidence; UNID is a 2026 base-year flow residual", "hold"])
# D4: GOV pool vs SS total-conserving split by observed SNA shares
sna = C.rows(I, "sna", "Data/Extracted/2024ss3_jp.csv"); cell = {r["cell"]: C.num(r["value"]) / 1000 for r in sna if r["cell"] in ("DR16", "DS16", "DT16", "DU16")}
sh_ss = cell["DT16"] / cell["DU16"]; tot = gg_model; ss_split = tot * sh_ss
br.append(["D4_candidate_GOV_SS_split_by_SNA_share", "NOT_ESTABLISHED(different date/boundary)", f"model GOV {M[('GOV','DEP')]['c_a']:.4f}/SS {M[('SS','DEP')]['c_a']:.4f}; SNA 2024CY SS share {sh_ss:.4f} would give SS {ss_split:.4f}", ss_split - M[("SS", "DEP")]["c_a"], 0.0, "", "model SS share %.3f vs SNA 0.149; the model SS account is a settlement deposit, not the SNA cash and deposits" % (M[("SS", "DEP")]["c_a"] / tot), "hold"])
w("Branch_Diagnostics.csv", ["branch", "status", "description", "amount_or_difference", "dep_counterpart_gap_after", "opening_net_effect", "blocking_issue", "note"], br)
# 5. fixed-rate interest arithmetic on D2 difference (illustrative rates)
w("Fixed_Rate_Interest_Arithmetic.csv", ["rate_assumption", "base_trn", "annual_interest_trn", "note"], [[r_, dif, dif * r_, "arithmetic only; rate is an illustrative constant, not endogenous GDP or credit effect"] for r_ in (0.001, 0.005, 0.01)])
# 6. common opening across the four series
AN = C.rows(I, "wk", "Results/Annual.csv"); CC = C.rows(I, "wk", "Results/Cash_and_Counterparty.csv")
SERS = sorted({r["series"] for r in AN if r["year"] == "2026"}); common = []
for s in SERS:
    rr = [r for r in AN if r["series"] == s and r["year"] == "2026"][0]; common.append([s, rr["capital_close"], rr["ss_identified_reserve"], rr["gdp_nominal"], rr["real_gdp"]])
cc27 = {(r["series"], r["account"]): r["account_open"] for r in CC if r["year"] == "2027"}
w("Common_Opening_Across_Series.csv", ["series", "capital_close_2026", "ss_identified_reserve_2026", "gdp_nominal_2026", "real_gdp_2026"], common)
w("Common_Opening_GOV_2027.csv", ["series", "account", "account_open_2027"], [[k[0], k[1], v] for k, v in sorted(cc27.items())])
# 7. unidentified
uni = [["HH OTHER/NFC OTHER (681.321/1418.553)", "None", "derived as total financial assets minus identified instruments; instrument split and counter-liability not identified"],
       ["GOV/SS OTHER assets (439.524/381.406)", "None", "model-fixed; instrument form and counterparty not identified (asset_form UNIDENTIFIED)"], ["FIN OTHER -236.092", "None", "balancing item without observed counterpart"],
       ["central/local/SS split of GG deposits at 2026-03-31", "None", "SNA split exists for 2024CY end only; BOJ flow of funds is general government only"], ["issuer of GG deposits among financial institutions", "None", "FIN aggregate only; BOJ, deposit-taking institutions and public financial institutions not split in the model"],
       ["holders outside the model of FIN deposit liability (observed 2329.642 vs model 1505.719)", "None", "boundary: model FIN includes only HH/NFC/ROW holders"], ["insurance/pension asset side of FIN FUND liability", "None", "model FIN FUND = HH holding only; observed FIN F/L includes other holders"],
       ["real assets and net worth", "None", "financial instruments only; real assets are not mixed with financial positions"], ["NPISH balance sheet", "None", "BOJ household sector includes NPISH; model NPISH only a 1.4827 loan liability"]]
w("Unidentified.csv", ["item", "status", "reason"], uni)
print("lineage_identical_BS_E1_2026", ident, "2027", ident27); print("series", SERS)
for r in rows_ev: print(r[:8])
for r in br: print(r[:5])
for g_ in gaps[:12]: print(g_)
# 8. 2026 base-year transition (open2026 -> open2027) of deposits by sector, model flows (not observed transactions)
tr = []
for (s, i), v in sorted(M.items()):
    if i != "DEP": continue
    a0, a1 = v["o_a"], v["c_a"]; l0, l1 = v["o_l"], v["c_l"]
    tr.append([s, i, a0, a1, a1 - a0, l0, l1, l1 - l0])
sa = sum(r[4] for r in tr); sl = sum(r[7] for r in tr)
tr.append(["SUM", "DEP", "", "", sa, "", "", sl])
w("Opening_Transition_2026_Deposits.csv", ["sector", "instrument", "asset_open2026", "asset_close2026", "asset_change", "liability_open2026", "liability_close2026", "liability_change"], tr)
# observed same-period GG deposit stock path (BOJ stock rows) for reference
gp = [[r["period"], r["period_basis"], C.num(r["value"]) / 1e4, r["cell"]] for r in SJ if r["account_kind"] == "STOCK" and r["sector"].startswith("8 一般政府") and "金融資産・負債残高" in r["sector"] and r["item"] == "A/A | 現金・預金" and r["value"] != ""]
w("Observed_GG_Deposit_Stock_Path.csv", ["period", "period_basis", "value_trn_jpy", "cell"], gp)
ND = {}
for r in AN:
    if r["year"] == "2026": ND.setdefault(r["series"], (r["capital_close"], r["ss_identified_reserve"], r["gdp_nominal"], r["real_gdp"]))
print("distinct_2026_values_across_all_series", len(set(ND.values())), "n_series", len(ND), "transition_asset_sum", sa, "liab_sum", sl)
four = {s: ND[s] for s in ("SQ_GOV", "F_GOV", "N3_GOV", "N3_BOTH_GOV")}
w("Lineage_And_Common_Checks.csv", ["item", "value"], [["Balance_Sheets(asset-linked) == E1 Balance_Sheets for all 2026 rows", ident], ["same for 2027 rows (series differ after the opening year)", ident27], ["distinct 2026 anchor tuples over 35 series", len(set(ND.values()))],
    ["4 target series share identical 2026 tuple (capital, SS reserve, nominal GDP, real GDP)", len(set(four.values())) == 1], ["GOV pool / SS account_open_2027 identical across 4 series", len({(r["account"], r["account_open"]) for r in CC if r["year"] == "2027" and r["series"] in four}) == 2]])
