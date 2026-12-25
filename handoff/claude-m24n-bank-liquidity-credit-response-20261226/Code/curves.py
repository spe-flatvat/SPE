"""Reaction curves and numeric basis.  curves.py RUNS   (from the delivery root, after analyze.py).
Source lines refer to the applied stage files (Overlay/) or, for behavior_run.py, to claude-agent-behavior-demand-formation-20261220/Code.
evidence: INSTITUTION = accounting / legal rule; OBSERVED_INIT = initial value or ratio from observed originals; ASSUMPTION = uncalibrated working value;
UNIDENTIFIED = no response in the model and no estimate."""
import csv, sys
import pandas as pd
BOJ = "https://www.boj.or.jp/statistics/boj/other/reservereq/junbi.htm"
H = "id route_priority name formula units slope_or_elasticity threshold bounds lag baseline scope source evidence".split()
rows = [
 ["C01", 1, "Bank lending capacity from liquidity", "cap = max(0, R - enc - m*D) / (leak + m)", "trn yen", "dcap/dR = 1/(leak+m) = 5.49; dcap/dD = -m/(leak+m) = -0.725 (leak 0.05, m 0.132)", "cap = 0 when (R-enc)/D <= m", "lower 0; no upper", "same year", "2027 opening R 397, D 1510, m 0.132", "all bank assets created with deposits (firm, household, government bond)", "fin_credit.py:70,80; NativeChoice.py:15", "ASSUMPTION (m, leak); OBSERVED_INIT (R, D)"],
 ["C02", 1, "Reserve ratio used by the bank", "m = 0.5 * opening R / D", "ratio", "d(capacity)/dm = -(R-enc+leak*D... see Curve_Points", "exhaustion year depends on m: Reserve_Ratio_Threshold", "model value 0.132", "fixed", "0.132", "STANDARD mode", "NativeCredit.py:23,27; legal reserve ratios 0.05-1.3% by deposit class and size: " + BOJ, "ASSUMPTION; legal ratio is INSTITUTION but a different concept, shown for scale only"],
 ["C03", 1, "Reserve roll (current rule)", "R' = R + all bank cash flows - leak * new loans", "trn yen", "1 per yen of bank payment, including payments to own depositors", "-", "-", "same year", "R 397", "switch unset", "fin_credit.py:26; NativeLiquidity.py cash_components", "ASSUMPTION (double records on-us payments as both deposit and reserve change)"],
 ["C04", 1, "Reserve roll (SPE_RESERVE_SCOPE=ONUS)", "R' = R - central-bank custody + set-off - leak * new loans", "trn yen", "0 per yen of on-us payment", "-", "-", "same year", "R 397", "diagnostic switch, default OFF", "NativeCredit.py; NativeLiquidity.py on_us_scope", "INSTITUTION (double entry, one consolidated deposit bank); no central-bank operations modelled"],
 ["C05", 2, "Settlement leak", "reserves -= 0.05 * new loans (deposits unchanged)", "share", "-0.05 per yen lent", "-", "0..", "same year", "0.05", "new incremental loans", "fin_credit.py:11", "ASSUMPTION (no observed counterpart; one-sided entry, not changed here)"],
 ["C06", 3, "Capital capacity", "cap = max(0, equity/k_min - assets), k_min = 0.5 * opening equity ratio", "trn yen", "1/k_min", "not binding in any run (>= 4700)", "lower 0", "same year", "-", "all bank assets", "fin_credit.py:68; NativeCredit.py:26", "ASSUMPTION"],
 ["C07", 1, "Bank purchase of government bonds", "approved = min(remaining offer, liquidity capacity, capital capacity) if expected profit > 0", "trn yen", "1 per yen of offer until capacity; each yen uses (leak+m)=0.182 of headroom", "headroom <= 0 -> 0, offer is unraised", "0..offer", "same year", "coupon 0.00698", "new-issue voluntary demand", "NativeChoice.py:93; gov_bond_market.py:75; NativeCredit.py:151", "ASSUMPTION (rank/return inputs)"],
 ["C08", 2, "Firm credit request", "request = max(0, maintenance + expansion - own - legacy_room); own = max(0, opening - floor + operating_cash - commitments)", "trn yen", "-1 per yen of own funds while positive", "zero when own >= desired investment", "lower 0", "same year", "legacy_room removed in the diagnostic baseline", "NFC", "CorporateFunding.py:16,18", "ASSUMPTION (rule); accounting identity"],
 ["C09", 2, "Firm / household borrower limit and approval", "approved <= min(request, lev * income base - loans, bank capacity)", "trn yen", "lev NFC 6, HH 2", "0 when loans >= lev * base", "0..request", "same year", "lev 6 / 2", "incremental credit", "fin_credit.py:66,67", "ASSUMPTION"],
 ["C10", 2, "Interest-rate response of credit demand", "none: request does not depend on any rate", "-", "0 (not implemented)", "-", "-", "-", "-", "firm and household", "CorporateFunding.py; behavior_run.py:83,102", "UNIDENTIFIED"],
 ["C11", 3, "Credit risk ranking and hurdle", "profit = rate - funding - PD*LGD/5 > 0", "per year", "mid: 0.01 - 0 - 0.005*0.5/5 = 0.0095", "approve if > 0", "lo/mid/hi = (.005,.001,.02)/(.01,0,.005)/(.015,0,.001)", "same year", "mid", "ranking only; no booked interest", "NativeChoice.py:6; credit_choice.py:34", "ASSUMPTION"],
 ["C12", 3, "Booked loan and deposit rates", "interest = stock * rate (deposit rate capped)", "per year", "loan 0.0124, deposit <= 0.00287", "-", "-", "opening stock", "R2", "direct bank interest", "NativeBankIncome.py:35", "ASSUMPTION here: fixed input of an earlier package, source not re-checked in this delivery"],
 ["C13", 3, "Loan repayment", "instalment = principal/5; paid = min(due, available funds); unpaid stays as arrears", "trn yen", "0.2 per yen lent per year", "funds < due -> arrears", "0..due", "1 year", "maturity 5", "incremental loans", "fin_credit.py:28,31", "ASSUMPTION"],
 ["C14", 2, "Household desired consumption", "Yp = 0.5 Yp(-1) + 0.5 Yd; C* = apc0 Yp + 0.3 (Yd-Yp) + 0.04 (dep - w* Yp); C = 0.7 C* + 0.3 C(-1) Yp/Yp(-1)", "trn yen", "dC/dC* = 0.7; dC*/d(dep) = 0.04; dC*/dYd = 0.5 apc0 + 0.15", "floor 0; financed by cash, deposits above floor and borrower room", ">= 0", "0.3 weight on previous year", "apc0, w* from observed ratios", "households", "behavior_run.py:13,78-90", "ASSUMPTION (coefficients); OBSERVED_INIT (apc0, w*)"],
 ["C15", 2, "Household consumption price response", "nominal desired = money target * consumer price factor (real quantity held)", "ratio", "quantity price elasticity 0 (alternatives -0.5 or -1 exist, default OFF, not adopted)", "-", "-", "same year", "rule unset", "market consumption", "HouseholdPrice.py", "UNIDENTIFIED (no estimate)"],
 ["C16", 2, "Firm investment demand", "maintenance = depreciation * business share * deflator; expansion = 0.1 vK max(0, Yexp - 0.95 capacity) psi; psi = clip(r/r_ref, 0, 1.5)", "trn yen", "d(expansion real)/dYexp = 0.1 vK psi = 0.37 psi (vK = 3.66)", "Yexp > 0.95 capacity", "expansion >= 0", "expected growth: 0.5 EMA", "u* 0.95, phi 0.1", "business; no interest-rate term", "behavior_run.py:101,102", "ASSUMPTION; OBSERVED_INIT (vK)"],
 ["C17", 1, "Bank dividend limit", "paid <= min(declared + payable, capital headroom, liquidity headroom (+m*dividend under ONUS))", "trn yen", "-", "headroom <= 0 -> dividend stays payable", "0..due", "payable carried", "-", "bank dividends to households and others", "fin_credit.py:118-126", "ASSUMPTION"],
 ["C18", 3, "Securities purchase by households / bank sale", "purchase wish = 0.05 * household headroom; sale limit = 0.02 * opening bank bonds", "trn yen", "0.05 / 0.02", "only if security return >= deposit return", "0..limit", "same year", "-", "secondary market", "NativeChoice.py:105-112; NativeAsset.py:7; credit_choice.py:102", "ASSUMPTION"],
]
rows[1][5] = "d(cap)/dm = -(D*leak + R - enc) / (leak+m)^2"
with open("Data/Curves_M24n.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(H); w.writerows(rows)
B = pd.read_csv("Data/Bank_Funds_Tracking_M24n.csv")
p = []
cap = lambda R, D, m, leak=.05: max(0.0, R - m * D) / (leak + m)
for R in (200, 250, 265, 300, 350, 400): p.append(("C01", "R", R, "D=2000, m=0.132, enc=0", cap(R, 2000, .132)))
for D in (1500, 1750, 2000, 2250, 2500): p.append(("C01", "D", D, "R=315, m=0.132, enc=0", cap(315, D, .132)))
for m in (.013, .066, .132, .264): p.append(("C02", "m", m, "R=315.8, D=2433 (MNRQ 2055)", cap(315.8, 2433, m)))
for own in (0, 50, 100, 150, 200): p.append(("C08", "own_funds", own, "desired investment 150, legacy_room 0; output=request", max(0, 150 - own)))
for y in (540, 551, 560, 580, 600): p.append(("C16", "Yexp", y, "capacity 580, vK 3.66, psi 1; output=real expansion", .1 * 3.66 * max(0, y - .95 * 580)))
for dy in (-10, 0, 10): p.append(("C14", "Yd - Yp", dy, "other terms fixed; output=change in desired C", .7 * .3 * dy))
with open("Data/Curve_Points_M24n.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["curve", "input", "input_value", "condition", "output"]); w.writerows((a, b, c, d, round(e, 4)) for a, b, c, d, e in p)
# First-order only: the accepted paths of R and D are held fixed while the ratio changes (no behavioural feedback, not a run).
out = []
for c in ("MNLQ", "MNRQ", "MNLF", "MNRF", "MNLN", "MNRN"):
    t = B[B.case == c].set_index("year")
    for m in (.013, .066, .10, .132, .15, .264):
        h = t.reserve_close - t.encumbered - m * t.deposit_close
        first = next((int(y) for y, v in h.items() if v <= 0), "")
        out.append((c, m, first, round(float(h.loc[2055]), 1)))
with open("Data/Reserve_Ratio_Threshold_M24n.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["case", "reserve_ratio_m", "first_year_headroom_le_0_fixed_path", "headroom_2055_fixed_path"]); w.writerows(out)
for r in out:
    if r[0] in ("MNLQ", "MNRQ"): print(r)
