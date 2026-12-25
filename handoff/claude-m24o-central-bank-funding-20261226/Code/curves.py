"""Added reaction curves, numeric basis, opening inventory.  curves.py RUNS  (from the delivery root).  Python -I -B.
The 18 curves of M24n are reused as they are (commit d3b7b29a, Data/Curves_M24n.csv); C04 there is superseded by C24 here.
evidence: INSTITUTION = accounting / legal rule; PUBLISHED = value read from a Bank of Japan page; ASSUMPTION = working value; UNIDENTIFIED = no estimate."""
import csv, sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import rd
R = sys.argv[1]
RATE = "https://www.boj.or.jp/en/mopo/mpmdeci/mpr_2026/k261218a.pdf"
COL = "https://www.boj.or.jp/mopo/measures/term_cond/yoryo33.htm"
HAIR = "https://www.boj.or.jp/mopo/measures/mkt_ope/operule01.htm"
PLAN = "https://www.boj.or.jp/about/organization/policyboard/pb_geppo/data/pbgp2606d.pdf"
LEGAL = "https://www.boj.or.jp/statistics/boj/other/reservereq/junbi.htm"
def w(path, head, rows):
    q = csv.writer(open(path, "w", newline="", encoding="utf-8"), lineterminator="\n"); q.writerow(head); q.writerows(rows)
H = "id name formula units slope threshold bounds lag source evidence".split()
w("Data/Curves_Added_M24o.csv", H, [
 ["C19", "Shortage against eligible demand", "need = max(0, (leak+m)*E - (A - repayment - interest)); E = capped loan requests + voluntary bond order; A = headroom at screen plus purchases already in deposits", "trn yen", "1/yen beyond the threshold; (leak+m) per yen of demand", "0 while (leak+m)*E <= A - repayment - interest", "lower 0", "same year", "NativeCBOps.plan", "ASSUMPTION (sizing rule)"],
 ["C20", "Bank of Japan secured loan", "loan = min(need, 0.93*bank government bonds)", "trn yen", "1 up to the collateral value, then 0", "collateral value", "0..collateral", "repaid after one year", "NativeCBOps.plan; " + HAIR + "; " + COL, "PUBLISHED (value ratio, term limit <= 10y); ASSUMPTION (1y, no quota)"],
 ["C21", "Loan cost", "interest_t = 0.015*loan_(t-1); principal_t = loan_(t-1)", "trn yen", "0.015", "-", "-", "1 year", "NativeCBOps.plan; " + RATE, "PUBLISHED (rate from 2026-12-21); ASSUMPTION (held to 2055)"],
 ["C22", "Secondary-market purchase of government bonds from the bank", "purchase = min(need, bank government bonds, 24)", "trn yen per year", "1 up to the cap, then 0", "24 per year", "0..24", "same year, permanent", "NativeCBOps.plan; " + PLAN, "PUBLISHED (2 trn a month from April 2027); ASSUMPTION (held to 2055, only when short, no redemption)"],
 ["C23", "Stress reserve ratio", "m = 1.0 * opening R / D (base 0.5 *)", "ratio", "-", "shortage from 2027 when m = 0.264", "-", "fixed", "NativeCredit.py SPE_LIQ_STRESS; legal ratios 0.05-1.3%: " + LEGAL, "ASSUMPTION (sensitivity; not the legal ratio)"],
 ["C24", "Reserve roll, corrected", "R' = R - leak*new loans + central-bank operations", "trn yen", "0 per yen of central-bank coupon held as custody", "-", "-", "same year", "NativeLiquidity.on_us_scope (SPE_CUSTODY_SCOPE=LIABILITY)", "INSTITUTION (double entry: custody is a bank liability)"],
])
pts = []
h = float(rd(R, "PSXQ", "Sector_Book").query("year==2026 and sector=='BANK' and instrument=='BOND'").asset.iloc[0])
for need in (0, 1, 5, 10, 24, 30, 50, 100, 200, 300, 600, 700):
    pts.append([need, min(need, 0.93 * h), min(need, h, 24.0), 0.015 * min(need, 0.93 * h)])
w("Data/Curve_Points_M24o.csv", ["shortage", "loan_C20_at_2027_holdings", "purchase_C22_at_2027_holdings", "next_year_interest_C21"], pts)
w("Data/Numeric_Basis_M24o.csv", ["item", "value", "unit", "as_of_or_period", "source", "use_in_model", "assumption", "scope", "evidence"], [
 ["loan rate", 0.015, "per year", "decided 2026-12-18, effective 12-21", RATE + " ; " + COL, "interest on the BoJ loan", "complementary deposit rate used (variable-rate method of the pooled-collateral operation); constant to 2055", "loan candidate only", "PUBLISHED + ASSUMPTION"],
 ["loan term", 1, "year", "guideline as published", COL, "repaid next year", "published limit is 10 years or less; 1 year chosen", "loan candidate only", "ASSUMPTION"],
 ["collateral value ratio", 0.93, "of market value", "current table", HAIR, "upper limit of the loan", "government bonds range 99-93% by residual maturity; model has no maturities, lowest used; market value = book", "loan candidate only", "PUBLISHED + ASSUMPTION"],
 ["purchase cap", 24.0, "trn yen per year", "plan decided 2026-06-16, from April 2027", PLAN, "upper limit of purchases", "2 trn a month x 12, constant to 2055; BoJ redemptions not modelled, so holdings only rise", "purchase candidate only", "PUBLISHED + ASSUMPTION"],
 ["reserve ratio base", 0.132, "ratio of deposits", "model opening", "M24n Curves C02", "required reserve proxy", "unchanged; not the legal ratio", "all runs without stress", "ASSUMPTION"],
 ["reserve ratio stress", 0.264, "ratio of deposits", "model opening", "existing LIQUIDITY mode of NativeCredit", "sensitivity to make the shortage appear", "not an estimate", "stress runs", "ASSUMPTION"],
 ["legal reserve ratios", "0.05-1.3%", "by deposit class and size", "current table", LEGAL, "not used; shown to separate the concepts", "-", "-", "PUBLISHED"],
 ["settlement leak", 0.05, "of new loans", "model", "M24n Curves C05", "reserve outflow with no counterpart", "counterpart unidentified; coefficient kept", "all runs", "ASSUMPTION (limited STOP)"],
 ["reserve interest (existing J2)", 0.005475, "per year", "existing connection, not updated", "NativeCB.py", "BoJ expense accrued, unpaid (no reserve creation)", "lower than the 1.5% used for the new loan; mismatch kept, not recalibrated", "all runs", "ASSUMPTION"],
])
# opening inventory (end of 2026)
sb = rd(R, "PBXQ", "Sector_Book"); sb = sb[sb.year == 2026]
cr = rd(R, "PBXQ", "Credit_Annual"); c27 = cr[cr.year == 2027].iloc[0]; boj = rd(R, "PBXQ", "BOJ_Annual").iloc[0]
note = {("BANK", "RESERVES"): "sector book; separate from the engine proxy", ("BOJ", "RESERVES"): "constant unless a candidate runs",
        ("BOJ", "BOND"): "no redemption or new purchase in the base", ("GOV", "BOND"): "issue and market allocation connected",
        ("BANK", "BOND"): "collateral / sale source of the candidates", ("INS_PENSION", "BOND"): "held by insurer and pension",
        ("BANK", "DEP"): "deposit liability", ("HH", "DEP"): "deposit asset of households"}
rows = [[r.sector, r.instrument, r.asset, r.liability, "Sector_Book 2026", note.get((r.sector, r.instrument), "")] for r in sb.itertuples()]
rows += [["BANK_ENGINE", "RESERVE_PROXY", c27.reserves_open_proxy, "", "Credit_Annual 2027 opening", "drives lending and bond purchases"],
         ["BANK_ENGINE", "DEPOSITS", "", c27.deposits_open, "Credit_Annual 2027 opening", ""],
         ["BANK_ENGINE", "FIRM_LOANS", c27.loans_nfc_open if "loans_nfc_open" in cr else c27.loans_open_nfc, "", "Credit_Annual 2027 opening", ""],
         ["BOJ", "COUPON_CUSTODY_OPENING_2027", boj.opening_custody, "", "BOJ_Annual 2027", "paid to government as tax and remittance when due"]]
w("Data/Opening_Inventory_M24o.csv", ["sector", "instrument", "asset", "liability", "source", "note"], rows)
w("Data/Connection_Status_M24o.csv", ["flow", "status", "note"], [
 ["government issue and bond market allocation", "CONNECTED", "existing"],
 ["central-bank coupon: government deposit to bank custody", "CONNECTED", "no reserve movement; corrected here"],
 ["central-bank tax and remittance to government deposit", "CONNECTED", "existing; the M24n deposit difference"],
 ["central-bank secured loan, repayment, interest", "CANDIDATE default OFF", "interest enters central-bank profit"],
 ["secondary-market purchase", "CANDIDATE default OFF", "coupon share moves to the central bank"],
 ["reserve interest on the deposit facility", "PARTLY", "accrued as unpaid; no cash, rate 0.5475%"],
 ["settlement leak of 5% of new loans", "UNIDENTIFIED (limited STOP)", "one-sided reserve outflow"],
 ["central-bank redemption of government bonds; bond prices; valuation losses", "NOT CONNECTED", ""],
 ["banknotes, government deposit at the central bank, interbank market", "NOT CONNECTED", "government deposit is held at the bank in this model"],
 ["price or rate effect of central-bank operations on demand", "NOT CONNECTED", "no rate response of spending"],
])
