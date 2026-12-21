"""Diagnostic 2026-2055 on latest fixed F annual inputs.  usage: analyze.py <inputs_dir> <out_dir>   All policy numbers below are ILLUSTRATIVE parameters (formal text defines none)."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, corp_f as K, profit_bridge as PB
inp, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
A = {int(r["year"]): r for r in C.rows(inp, "wd3", "Results/Annual.csv") if r["series"] == "F"}
RATE = 0.23                                   # FORMAL_TEXT 4.6
LIFE = 10                                     # ILLUSTRATIVE normal tax life (not in text)
RAMP_START, RAMP_END = 2027, 2035             # ILLUSTRATIVE surcharge steps (text: 段階的、幅・期間未定)
CASES = {"OFF": dict(sur=False, hyp=False), "SUR_TAX": dict(sur=True, hyp=False, kind="TAX", smax=0.10), "SUR_INC": dict(sur=True, hyp=False, kind="INCOME", smax=0.01),
         "HYP_a50": dict(sur=False, hyp=True, q=1.0, a=0.5), "HYP_full": dict(sur=False, hyp=True, q=1.0, a=1.0), "HYP_q50_full": dict(sur=False, hyp=True, q=0.5, a=1.0),
         "BOTH_TAX": dict(sur=True, hyp=True, kind="TAX", smax=0.10, q=1.0, a=1.0), "BOTH_INC": dict(sur=True, hyp=True, kind="INCOME", smax=0.01, q=1.0, a=1.0)}
def s_of(y, smax): return 0.0 if y < RAMP_START else smax * min(1.0, (y - RAMP_START + 1) / (RAMP_END - RAMP_START + 1))
def fl(x): return float(x) if x not in ("", None) else float("nan")
rows = []; chk = []
for name, c in CASES.items():
    coh = {}; carry = 0.0; arrears = 0.0; cumd = cump = 0.0; cum_extra = cum_used = 0.0; lost_tot = 0.0; unabs_years = 0; neg_tax = 0
    for y in range(2026, 2056):
        a = A[y]; tax0 = fl(a["corporate_tax_accrued"]) if a["corporate_tax_accrued"] else 0.0; prof = fl(a["entrepreneurial_profit"])
        full = fl(a["fulfilment_cash"]) + fl(a["fulfilment_credit"]); dr = full / (full + fl(a["fulfilment_undelivered"])) if (full + fl(a["fulfilment_undelivered"])) > 0 else 0.0
        order = fl(a["enterprise_investment_gross_order"]) if a["enterprise_investment_gross_order"] else 0.0
        if c["hyp"] and y >= 2027: coh[y] = c["q"] * order * dr          # ELIGIBLE delivered cost (aggregate delivered ratio proxy)
        pr = (fl(a["corporate_tax_cash"]) / tax0) if tax0 > 0 else 1.0
        if y < 2027 or not (c["sur"] or c["hyp"]):
            o = dict(extra_deduction=0.0, used=0.0, carry_out=carry, lost=0.0, hyper_tax_change=0.0, surcharge=0.0, delta_accrued=0.0, tax_total=tax0, unabsorbed_saving=0.0)
        else:
            o = K.corporate_year(tax0, prof, RATE, coh, y, LIFE, c.get("a", 1.0), c.get("kind"), s_of(y, c.get("smax", 0.0)), None, carry, c["sur"], c["hyp"])
        cash_room = max(0.0, prof)   # cannot pay more than the pre-tax profit proxy in the year (no automatic funding)
        st = K.settle(o["delta_accrued"], min(1.0, pr), arrears, cash_room)
        fl_ = K.funds_link(st["paid_total"]); carry = o["carry_out"]; arrears = st["arrears_close"]
        cum_extra += o["extra_deduction"]; cum_used += o["used"]; lost_tot += o["lost"]; unabs_years += o["unabsorbed_saving"] > 1e-12; neg_tax += o["tax_total"] < -1e-12
        cumd += o["delta_accrued"]; cump += st["paid_total"]
        bal_acc = K.balance(coh, y, LIFE, "ACC", c.get("a", 1.0)) if c["hyp"] else 0.0; bal_sl = K.balance(coh, y, LIFE, "SL") if c["hyp"] else 0.0
        rows.append(dict(case=name, year=y, tax_existing=tax0, profit_proxy=prof, eligible_cohort_cost=coh.get(y, 0.0), delivered_ratio=dr, surcharge_rate=s_of(y, c.get("smax", 0.0)) if c["sur"] else 0.0,
                         surcharge=o["surcharge"], extra_deduction=o["extra_deduction"], deduction_used=o["used"], carry_out=o["carry_out"], hyper_tax_change=o["hyper_tax_change"],
                         delta_accrued=o["delta_accrued"], tax_total=o["tax_total"], unabsorbed_saving=o["unabsorbed_saving"], paid_total_delta=st["paid_total"], new_arrears=st["new_arrears"],
                         arrears_close=st["arrears_close"], investable_funds_delta=fl_["investable_funds_delta"], gov_cash_delta=fl_["gov_cash_delta"], cum_delta_accrued=cumd, cum_paid_delta=cump,
                         tax_balance_sl=bal_sl, tax_balance_acc=bal_acc, tax_balance_diff=bal_sl - bal_acc))
    last = rows[-1]
    if c["hyp"]:
        chk.append((f"C_{name}_timing", "Σ extra deduction = SL balance − ACC balance at 2055 (timing identity)", "PASS" if abs(cum_extra - last["tax_balance_diff"]) < 1e-9 else "FAIL", f"{cum_extra:.6f} vs {last['tax_balance_diff']:.6f}"))
        chk.append((f"C_{name}_usage", "Σ used + carry_end + lost = Σ extra deduction", "PASS" if abs(cum_used + last["carry_out"] + lost_tot - cum_extra) < 1e-9 else "FAIL", f"used {cum_used:.3f} carry {last['carry_out']:.3f} lost {lost_tot:.3f}"))
    chk.append((f"C_{name}_floor", "total tax never negative (no refund)", "PASS" if neg_tax == 0 else "FAIL", ""))
    chk.append((f"C_{name}_funds", "Δinvestable funds + Δgovernment cash = 0 every year", "PASS" if all(abs(r["investable_funds_delta"] + r["gov_cash_delta"]) < 1e-12 for r in rows if r["case"] == name) else "FAIL", ""))
    if unabs_years: chk.append((f"C_{name}_unabsorbed", "years where hyper saving exceeded the model's existing tax (unabsorbed, not refunded)", "INFO", str(unabs_years)))
off = [r for r in rows if r["case"] == "OFF"]
chk.append(("C_OFF", "OFF case: zero change every year and existing tax = Work corporate_tax_accrued", "PASS" if all(abs(r["delta_accrued"]) < 1e-15 for r in off) else "FAIL", ""))
# profit_bridge connection (representative year 2035, BOTH_TAX)
r35 = next(r for r in rows if r["case"] == "BOTH_TAX" and r["year"] == 2035)
x = dict(os_net=100.0, prop_rec=20.0, prop_paid_nondiv=30.0, div_existing=10.0, tax_existing=r35["tax_existing"], transfers_net=0.0, cfc_cash=40.0, capex=50.0)
b0, _ = PB.step(x, {}, PB.initial_state()); b1, _ = PB.step({**x, "tax_existing": r35["tax_total"]}, {}, PB.initial_state())
chk.append(("C_bridge", "profit_bridge.step: investable funds change = −Δtax paid (2035 BOTH_TAX)", "PASS" if abs((b1["investable_funds"] - b0["investable_funds"]) + (r35["tax_total"] - r35["tax_existing"])) < 1e-9 else "FAIL", f"Δtax {r35['tax_total']-r35['tax_existing']:.4f}"))
for name in ("HYP_a50", "HYP_full", "HYP_q50_full"):
    sub = [r for r in rows if r["case"] == name]
    chk.append((f"C_{name}_deferral", "cumulative tax saving = −rate × (SL balance − ACC balance): the saving is a deferral, not a permanent cut", "PASS" if abs(sub[-1]["cum_delta_accrued"] + RATE * sub[-1]["tax_balance_diff"]) < 1e-6 else "FAIL", f"{sub[-1]['cum_delta_accrued']:.4f} vs {-RATE*sub[-1]['tax_balance_diff']:.4f}"))
with open(os.path.join(out, "Corp_Diagnostic.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(rows)
S = []
for name in CASES:
    sub = [r for r in rows if r["case"] == name]; g = lambda y, k: next(r[k] for r in sub if r["year"] == y)
    S.append(dict(case=name, delta_accrued_2030=g(2030, "delta_accrued"), delta_accrued_2035=g(2035, "delta_accrued"), delta_accrued_2055=g(2055, "delta_accrued"), cum_delta_accrued=sub[-1]["cum_delta_accrued"], cum_paid_delta=sub[-1]["cum_paid_delta"],
                  arrears_close_2055=sub[-1]["arrears_close"], carry_out_2055=sub[-1]["carry_out"], tax_balance_diff_2055=sub[-1]["tax_balance_diff"],
                  investable_funds_delta_2035=g(2035, "investable_funds_delta"), cum_investable_funds_delta=-sub[-1]["cum_paid_delta"]))
with open(os.path.join(out, "Corp_Summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(S[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(S)
with open(os.path.join(out, "Parameters.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "value", "status", "basis"])
    w.writerow(["corporate_rate", RATE, "FORMAL_TEXT", "FreedomPolicies 4.6: 法人税率23%を基本"])
    w.writerow(["surcharge rate/scope/steps/base", "UNDEFINED", "FORMAL_TEXT_UNDEFINED", "4.6: 制度の具体化に際して定める。入力値から逆算しない"])
    w.writerow(["hyper depreciation rate/scope", "UNDEFINED", "FORMAL_TEXT_UNDEFINED", "同上"])
    w.writerow(["surcharge s_max (TAX 0.10 / INCOME 0.01)", "0.10 / 0.01", "ILLUSTRATIVE_NOT_POLICY", "感度。政策条件ではない"]); w.writerow(["surcharge ramp", f"{RAMP_START}-{RAMP_END} linear", "ILLUSTRATIVE_NOT_POLICY", "段階的の語のみ本文"])
    w.writerow(["normal tax life", LIFE, "ILLUSTRATIVE_NOT_POLICY", "モデルに税務償却系列なし"]); w.writerow(["acceleration a", "0.5 / 1.0", "ILLUSTRATIVE_NOT_POLICY", "1.0=全額即時"]); w.writerow(["eligible share q", "1.0 / 0.5", "ILLUSTRATIVE_NOT_POLICY", "適格資産の範囲は本文なし"])
    w.writerow(["start year of hyper depreciation", 2027, "FORMAL_TEXT_PATH_TABLE", "実施経路表: 2027年にハイパー償却（細目未定）"]); w.writerow(["carry-forward of unused deduction", "allowed", "ASSUMPTION", "本文なし。lost列で不許可時の失効額を別掲可能"])
    w.writerow(["taxable income", "entrepreneurial_profit (Work)", "PROXY", "税務調整後所得は未識別。会計利益プロキシ"]); w.writerow(["eligible cost", "q x enterprise_investment_gross_order x delivered ratio", "PROXY", "納品比=(現金+信用)/(現金+信用+未納品)の集計比"])
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "status", "detail"]); w.writerows(chk)
for c_ in chk: print(c_)
print({k: sum(1 for c_ in chk if c_[2] == k) for k in ("PASS", "INFO", "FAIL")})
for s_ in S: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s_.items()})
