"""M24ar self-checks (not independent verification; adapted from checks_aq.py, tolerances unchanged).
C13 is computed exactly as before.  C13Y is an added diagnostic: C13 reads the "iteration" column, and the rows written by
the wedge search carry the running row count over all years there, so it is not the count of one year.
C13Y counts one year: largest plain-loop index of that year + number of wedge-search rows of that year.
usage: python -I -B checks_ar.py one <runs dir> <tag> <store dir>                 (per finished run)
       python -I -B checks_ar.py final <store dir> <delivery dir>
Run tags are growth_scenario_condition_policy."""
import csv, hashlib, io, json, sys, collections
from pathlib import Path
import pandas as pd

TOL = 1e-8


def one(runs, t, store):
    d_ = runs / ("X_" + t)

    def rd(f):
        p = d_ / f
        return pd.read_csv(p, low_memory=False) if p.exists() and p.stat().st_size > 2 else None

    agg = collections.defaultdict(lambda: [0, 0, 0.0])

    def acc(cid, value, limit=TOL):
        a = agg[cid]; v = float(value)
        a[0] += 1; a[2] = max(a[2], v)
        if not v <= limit:
            a[1] += 1

    g, case, cond, pol = t.split("_")
    var = "OFF" if cond == "M" else "V2" if cond == "PV2" else "V1"
    m = rd("Government_Market.csv")
    acc("C03", (m.settled + m.unraised - m.net_need).abs().max())
    acc("C04", m.boj_underwriting.abs().max())
    for who in ("fin", "hh", "nfc"):
        acc("C05", (m[who + "_actual"] - m[who + "_approved"]).max())
    acc("C06", (m.offer - m.net_need).max())
    acc("C07b", m.above_frame.abs().max())
    dr = rd("Debt_Roll_Annual.csv")
    acc("C08", dr.identity_residual.abs().max(), 1e-6)
    tot = dr[dr.holder == "TOTAL"]
    acc("C09", (tot.maturity_redemption - tot.refunding_issue).abs().max())
    off = tot.close - tot.gov_liability_close
    acc("C10", off.max() - off.min(), 1e-6)
    gc = rd("Native_Government_Cash.csv")
    acc("C23", gc.cash_identity.abs().max())
    acc("C24", gc.fin_deposit_counterparty_residual.abs().max())
    c = rd("Cash_Annual.csv")
    acc(f"C11_{g}_{var}", max(0.0, -c[[x for x in c.columns if x.startswith("dep_")]].min().min()), 1e-6)
    acc(f"C12_{g}_{var}", c.negative_funding_cases.abs().max() if "negative_funding_cases" in c else 0.0)
    # M24an: deposit roll per sector, unpaid-stock roll per payer, loan roll, repayment within funds and due
    y = c.set_index("year")
    j = rd("accounting_journal.csv").set_index(["year", "sector"])
    U, R = rd("unpaid_lines.csv"), rd("repayments.csv")
    for col_ in [x for x in y.columns if x.startswith("dep_")]:
        s_ = col_[4:]
        if s_ not in j.index.get_level_values("sector"):
            continue
        part = j.xs(s_, level="sector")
        acc("C25", (y[col_].diff() - part.cash_net - part.repayment_net - part.financing_net).iloc[1:].abs().max(), 1e-6)
    for col_ in [x for x in y.columns if x.startswith("pay_") and x != "pay_ROW"]:
        s_ = col_[4:]
        new_ = U[U.payer == s_].groupby("year").unpaid.sum().reindex(y.index).fillna(0.0)
        old_ = R[R.payer == s_].groupby("year").paid.sum().reindex(y.index).fillna(0.0)
        acc("C26", (y[col_].fillna(0.0).diff() - new_ + old_).iloc[1:].abs().max(), 1e-6)
    K = rd("Credit_Annual.csv")
    for who in ("hh", "nfc"):
        acc("C27", (K["loans_open_" + who] + K["executed_" + who] - K["principal_" + who] + K["legacy_loan_net_" + who]
                    - K[f"loans_{who}_close"]).iloc[1:].abs().max(), 1e-6)
    acc("C28", (K.principal_nfc - K.repayment_funds_nfc).max())
    acc("C28", (K.principal_nfc - K.scheduled_nfc - K.opening_due_nfc).max())
    # M24ao: once opening bank equity is not positive, no new loans and no net increase of bank bond holdings
    for i in range(1, len(K)):
        if K.equity_close.iloc[i - 1] <= 0:
            acc("C30", K.executed_hh.iloc[i] + K.executed_nfc.iloc[i])
            acc("C30", K.bonds_close.iloc[i] - K.bonds_close.iloc[i - 1])
    L_ = rd("ledger.csv")
    # M24ao: the long-term care base equals the in-kind purchases actually paid in the ledger
    pt = rd("Policy_Tax.csv")
    if pt is not None and "care_inkind_base" in pt and pt.care_inkind_base.abs().max() > 0:
        paid = L_[(L_.payer == "SS_LTC") & (L_.payee == "NFC") & (L_["item"] == "ss_inkind_market_purchases")].groupby("year").paid.sum()
        ptx = pt.set_index("year")
        acc("C32", (ptx.care_inkind_base - paid.reindex(ptx.index).fillna(0.0)).abs().max(), 1e-6)
    # M24ao: N3 replaces the identified existing income tax (no double levy); classes separated from the base stay below the gross
    ptax = rd("Personal_Tax.csv")
    if pol == "N3" and ptax is not None and "displaced" in ptax:
        acc("C33", (ptax.displaced - ptax.common * ptax.transition * ptax.coverage).abs().max())
    cb = rd("Common_Base_Annual.csv")
    if cb is not None and "cls" in cb:
        g_ = cb.groupby("year")
        acc("C34", (g_.base.sum() - g_.gross.first()).max(), 0.0)
        acc("C34", (cb.groupby(["year", "cls"]).size() - 1).max(), 0)
    it = rd("Iterations.csv")
    acc("C13", it.groupby("year").iteration.max().max(), 1800)
    w_ = it.phase.notna() if "phase" in it else pd.Series(False, index=it.index)
    per_year = it[~w_].groupby("year").iteration.max().add(it[w_].groupby("year").size(), fill_value=0)
    acc("C13Y", per_year.max(), 1800)
    n_w = it[w_].groupby("year").size()
    iters = []
    for yr, grp in it.groupby("year"):
        col, one_ = float(grp.iteration.max()), float(per_year.loc[yr])
        if col > 1800 or one_ > 1800 or yr in n_w.index:
            last_ = grp.iloc[-1]
            res = {c_: float(last_[c_]) for c_ in grp.columns if c_.endswith("residual") and pd.notna(last_[c_])}
            worst = max(res, key=lambda c_: abs(res[c_]))
            iters.append(dict(tag=t, year=int(yr), column_value=col, year_count=one_, wedge_rows=int(n_w.get(yr, 0)),
                              largest_final_residual=worst, value=res[worst]))
    f = rd("F_Rebate_Annual.csv")
    if pol != "F":
        acc("C14", 0 if list(f.status) == ["INERT_NOT_F"] else 1, 0)
    else:
        acc("C15", (f.repayment_paid - f.repayment_scheduled).abs().max())
        cash = f.rebate_booked + f.repayment_scheduled - f.free_cash
        if set(f["mode"]) <= {"CASH", "DEFER"}:
            acc("C16", cash.max())
        acc("C17", (f.repayment_scheduled - f.maturing).max())
        acc("C18", f.rebate_arrears_close.abs().max())
        sus = f[f.suspended.astype(bool)]
        if len(sus):
            acc("C22", (sus.rebate_booked.abs() + sus.repayment_scheduled.abs()).max())
    dl = rd("F_Defer_Ledger.csv")
    if dl is not None and f is not None and pol == "F":
        ex = dl.groupby("source_year")[["executed_repayment", "executed_rebate"]].sum()
        last = dl.sort_values("year").groupby("source_year").last()
        plan = dl.groupby("source_year")[["planned_repayment", "planned_rebate"]].first()
        acc("C19", (plan.planned_repayment - ex.executed_repayment - last.unexecuted_repayment).abs().max())
        acc("C19", (plan.planned_rebate - ex.executed_rebate - last.unexecuted_rebate).abs().max())
        acc("C20", abs(f.planned_rebate.sum() + f.planned_repayment.sum() - ex.values.sum() - f.sort_values("year").deferred_balance.iloc[-1]), 1e-6)
    # ---- M24ap: bridge register, reserve draws and no double filling
    q = rd("SS_Compare_Annual.csv")
    if q is not None:
        q = q.set_index("year")
        bur = rd("SS_Burden_Annual.csv")
        bur = bur.set_index("year") if bur is not None else None
        pen = rd("Pension_Draw_Annual.csv")
        pdraw = pen.set_index("year").draw.reindex(q.index).fillna(0.0) if pen is not None else pd.Series(0.0, index=q.index)
        if "bridge_issue_PEN" in q:
            cap_months = 12.0 if cond == "S3L" else 3.0
            for k in ("PEN", "MED", "LTC", "OTH"):
                op, iss, red, clo = (q[f"bridge_{x}_{k}"] for x in ("open", "issue", "redemption", "close"))
                acc("P01", (op - red + iss - clo).abs().max())
                acc("P01", (clo.shift(1).fillna(0.0) - op).abs().max())
                acc("P01", abs(iss.sum() - red.sum() - clo.iloc[-1]))
                acc("P02", (iss - (q["bridge_cap_" + k] - (op - red)).clip(lower=0.0)).max())
                acc("P02", (q["bridge_cap_" + k] - cap_months / 12.0 * q["outlays_prev_" + k]).abs().max())
                acc("P02", (iss * q["structural_" + k]).abs().max())
                # every tranche of year v is redeemed in five equal parts over v+2 .. v+6
                sched = sum(iss.shift(j).fillna(0.0) for j in range(2, 7)) / 5.0
                acc("P03", (sched - red).abs().max())
                acc("P04", (bur["surcharge_" + k].reindex(q.index).fillna(0.0) - red - q["bridge_interest_" + k]).abs().max())
                acc("P04", (bur["bridge_" + k].reindex(q.index).fillna(0.0) - iss).abs().max())
        for k in ("PEN", "MED", "LTC", "OTH"):
            own = pdraw if k == "PEN" else q["fund_draw_" + k] if "fund_draw_" + k in q else 0.0 * pdraw
            iss = q["bridge_issue_" + k] if "bridge_issue_" + k in q else 0.0 * pdraw
            acc("P06", (own + iss - q["unpaid_open_" + k]).max())
        for k, pool in (("MED", 5.8662 - 0.8856), ("LTC", 1.0758 + 0.1139)):
            if "fund_draw_" + k in q:
                d_k = q["fund_draw_" + k]
                acc("P05", max(0.0, -d_k.min())); acc("P05", d_k.sum() - pool)
                acc("P05", (pool - d_k.cumsum() - q["fund_pool_close_" + k]).abs().max())
        if cond in ("S5", "S5D", "PS5") and bur is not None:
            for k in ("PEN", "MED", "LTC", "OTH"):
                if "revision_total_" + k in bur:
                    r_ = bur["revision_total_" + k].reindex(q.index).fillna(0.0)
                    acc("P07", (r_ * (1 - q["structural_" + k])).abs().max())
                    acc("P07", (r_ * q["bridge_issue_" + k]).abs().max())
    # reserve sales (pension and health / care) are the only movements of the social fund's other assets
    b_ = rd("Balance_Sheets.csv")
    oth = b_[(b_.sector == "SS") & (b_.instrument == "OTHER")].set_index("year").flow
    oth = oth[oth.index >= 2027]
    total = pd.Series(0.0, index=oth.index)
    pen_ = rd("Pension_Draw_Annual.csv")
    if pen_ is not None:
        total += pen_.set_index("year").draw.reindex(oth.index).fillna(0.0)
    if q is not None:
        for c_ in q.columns:
            if c_.startswith("fund_draw_"):
                total += q[c_].reindex(oth.index).fillna(0.0)
    acc("P08", (oth + total).abs().max(), 1e-6)
    ps = rd("Public_SS_Annual.csv")
    acc("P09", ps.cash_residual.abs().max())
    # ---- M24aq
    seq = rd("principal_sequence.csv")
    if seq is not None and "principal_paid" in seq:
        acc("A01", (seq.principal_paid - seq.deposit_after_settlement.clip(lower=0.0)).max(), 1e-6)
        acc("A02", (-seq.closing_deposit).max(), 1e-6)
    P_ = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")
    k_ = rd("Kernel_ON_Annual.csv").set_index("year")
    yrs = range(2027, 2056)
    if "HH_native_cash_current" in k_:
        f_ = L_[(L_.year >= 2027) & ~L_["item"].str.startswith(P_)]
        cur = f_[f_.payee == "HH"].groupby("year").paid.sum() - f_[f_.payer == "HH"].groupby("year").paid.sum()
        fund = rd("ROW_Funding.csv")
        cp = fund.groupby("year").hh_coupon.sum() if fund is not None and "hh_coupon" in fund else pd.Series(dtype=float)
        acc("A03", (k_.HH_native_cash_current.reindex(yrs) - cur.reindex(yrs).fillna(0.0) - cp.reindex(yrs).fillna(0.0)).abs().max(), 1e-6)
    if "recv_HH" in y:
        due = L_[(L_.payee == "HH") & (L_.payer != "CLR")]
        new_ = (due.accrued - due.paid).groupby(due.year).sum().reindex(y.index).fillna(0.0)
        old_ = R[(R.payee == "HH") & (R.payer != "CLR")].groupby("year").paid.sum().reindex(y.index).fillna(0.0)
        acc("A04", (y.recv_HH.fillna(0.0).diff() - new_ + old_).loc[2028:].abs().max(), 1e-6)
    if cb is not None and "cls" in cb and (cb.cls == "MEDCOPAY").any():
        m_ = cb[cb.cls == "MEDCOPAY"].set_index("year")
        m_ = m_[m_.index >= 2027]
        if pol == "SQ":
            acc("A05", (m_.removed_tax - m_.moved_to_remainder).abs().max(), 1e-9)
        if pol != "F":
            acc("A06", (m_.output_tax.abs() + m_.input_credit.abs() + m_.net_payable.abs()).max(), 1e-12)
    hashes = [[t, p.name, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()] for p in sorted(d_.glob("*.csv"))]
    stripped = ""
    if (d_ / "Policy_Tax.csv").exists():
        rows_ = list(csv.reader(io.StringIO((d_ / "Policy_Tax.csv").read_text(encoding="utf-8"), newline="")))
        drop = [i for i, c_ in enumerate(rows_[0]) if c_ in ("care_inkind_base", "care_output_vat", "care_input_credit")]
        if drop and all(float(r_[i] or 0) == 0.0 for r_ in rows_[1:] for i in drop):
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerows([[v for i, v in enumerate(r_) if i not in drop] for r_ in rows_])
            text = buf.getvalue()
            stripped = hashlib.sha256(text.encode("utf-8")).hexdigest()
    last = int(rd("Kernel_ON_Annual.csv").year.max())
    (store / (t + ".check.json")).write_text(json.dumps(dict(tag=t, last_year=last, agg=agg, hashes=hashes, policy_tax_stripped=stripped, iterations=iters)))


NAMES = {"A01": "principal paid not above the deposit left after current claims and recoveries (1e-6)",
         "A02": "non-financial firm year-end deposit not negative in the principal sequence (1e-6)",
         "A03": "household consumption cash income = settled ledger cash + government bond coupon (1e-6)",
         "A04": "household receivable roll = unpaid by named payers - recoveries (1e-6)",
         "A05": "SQ: exempting the patient charge leaves the SQ tax unchanged",
         "A06": "SQ and N3: no consumption tax booked on the patient charge",
         "C03": "bond settled + unraised = borrowing need", "C04": "no central-bank underwriting", "C05": "purchase within buyer approval",
         "C06": "order not above borrowing need", "C07": "order within the frame (framed conditions)", "C07b": "nothing above frame when no frame",
         "C08": "debt roll holder identity (1e-6)", "C09": "maturity redemption = refunding issue",
         "C10": "holder total minus government bond liability is the same every year (1e-6; pre-existing opening offset)",
         "C13": "iterations within 1800 (column as written; wedge-search rows carry a cross-year row count)",
         "C13Y": "evaluations of one year within 1800 (added M24ar diagnostic)", "C14": "F allocation inert for SQ and N3", "C15": "scheduled repayment actually paid",
         "C16": "rebate + repayment within free cash", "C17": "repayment within maturing bonds", "C18": "no rebate arrears",
         "C19": "deferral ledger conservation by source year", "C20": "planned = executed + deferred balance (1e-6)",
         "C21": "unpaid decomposition residual (1e-6)", "C22": "nothing executed in suspended years",
         "C23": "government and social-security cash conservation", "C24": "government deposits matched by the counterparty",
         "C25": "sector deposit roll = current cash + old repayments + financing (1e-6)",
         "C26": "unpaid stock roll per payer except ROW (ROW: native servicing assertion) (1e-6)",
         "C27": "loan roll HH and NFC: open + new - principal + legacy amortisation = close (1e-6)",
         "C28": "NFC principal within repayment funds and within due",
         "C29": "consolidated bank equity not negative in any year (capital constraint)",
         "C30": "after opening equity <= 0: no new loan and no net increase of bank bonds",
         "C32": "long-term care base = in-kind purchases paid in the ledger (1e-6)",
         "C33": "N3 replaces exactly the identified existing income tax (no double levy)",
         "C34": "separated classes unique and below the gross purchase",
         "P01": "bridge register: open - redemption + issue = close, carried year to year, issued - redeemed = outstanding 2055",
         "P02": "bridge issue within the cap and zero while the scheme is structural",
         "P03": "each bridge tranche redeemed in five equal parts over v+2..v+6 (terminates)",
         "P04": "bridge disbursement and redemption surcharge equal in the fiscal rows and the register",
         "P05": "health / care reserve draws within the identified pools and pool roll",
         "P06": "reserve draw + bridge not above the year-opening unpaid of the scheme",
         "P07": "S5: revision only for structural schemes, never together with a bridge issue",
         "P08": "reserve draws posted in the ledger = pension draw + health / care draws",
         "P09": "social-fund scheme cash identity"}
for g_, gn in (("G0", "0%"), ("GM", "-0.5%")):
    for v_ in ("OFF", "V1", "V2"):
        NAMES[f"C11_{g_}_{v_}"] = f"no negative year-end deposits, growth {gn}, switches {v_} (1e-6)"
        NAMES[f"C12_{g_}_{v_}"] = f"no negative funding case, growth {gn}, switches {v_}"


def final(store, out):
    rows = []

    def add(cid, name, n, bad, worst="", note=""):
        rows.append(dict(id=cid, check=name, items=n, failures=bad, worst=worst, result=("PASS" if not bad else "FAIL") if n else "NO_ITEMS", note=note))

    R = {j.name[:-11]: json.loads(j.read_text()) for j in sorted(store.glob("G*.check.json"))}
    want = [l.split()[0] for l in open(out / "Config/Jobs.txt") if l.strip()]
    add("C01", "all registered runs reach 2055", len(want), sum(1 for t in want if t not in R or R[t]["last_year"] != 2055),
        note=";".join(t for t in want if t not in R or R[t]["last_year"] != 2055))
    agg = collections.defaultdict(lambda: [0, 0, 0.0, []])
    for t, v in R.items():
        for k, (n_, b_, w_) in v["agg"].items():
            a = agg[k]; a[0] += n_; a[1] += b_; a[2] = max(a[2], w_)
            if b_: a[3].append(t)
    for v in pd.read_csv(out / "Data/Unpaid_Decomposition.csv").residual.abs():
        a = agg["C21"]; a[0] += 1; a[2] = max(a[2], v); a[1] += int(not v <= 1e-6)
    eq = pd.read_csv(out / "Data/Annual_Comparison.csv").groupby("run").bank_equity.min()
    for t, v in eq.items():
        a = agg["C29"]; a[0] += 1; a[2] = max(a[2], -v); a[1] += int(v < -1e-6)
        if v < -1e-6: a[3].append(t)
    for k in sorted(NAMES):
        a = agg[k]
        if k.startswith(("C11", "C12")) and not a[0]:
            continue
        add(k, NAMES[k], a[0], a[1], f"{a[2]:.3g}", ";".join(sorted(set(a[3]))[:12]))
    pd.DataFrame(rows).to_csv(out / "Results/Checks.csv", index=False)
    pd.DataFrame([x for t in sorted(R) for x in R[t]["iterations"]]).to_csv(out / "Results/Iteration_Counts.csv", index=False)
    with open(out / "Results/Raw_Run_Hashes.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["tag", "file", "bytes", "sha256"])
        for t in sorted(R):
            w.writerows(R[t]["hashes"])
    for r in rows:
        print(r["id"], r["result"], r["items"], r["failures"], r["worst"], r["note"][:120])


if sys.argv[1] == "one":
    one(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
else:
    final(Path(sys.argv[2]), Path(sys.argv[3]))
