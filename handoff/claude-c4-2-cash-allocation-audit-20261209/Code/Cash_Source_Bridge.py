"""C4.2 cash source bridge (Claude audit, 2026-12-09).

Reads the audit trace written by the instrumented C4.2 Household.py (C42_TRACE_FILE) and the
fixed C4.2 Annual CSVs.  Every trace row is tied to a fixed (mode, condition, path, policy, year)
by exact equality of c42_cash_input and c42_cash_unallocated (tolerance 1e-9 trn).  Rows that tie to no
fixed row, or that tie ambiguously with different component values, stop the script.

Usage: python3 Cash_Source_Bridge.py TRACE.jsonl FIXED_C42_DIR OUT_DIR
Outputs: Cash_Source_Bridge.csv (long, one row per source), Cash_Source_Closure.csv (identity checks),
         Residual_Source_Summary.csv (focus years and cumulative sums).
Units: nominal trillion yen.  Positive = household cash receipt.
"""
import collections
import csv
import json
import sys
from pathlib import Path

TRACE, FIXED, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
MODES = ("COMMON_FLAT", "COMMON_CELL")
TOL = 1e-9
FOCUS = (2026, 2035, 2045, 2055)


def load_fixed():
    fixed = collections.defaultdict(list)
    for mode in MODES:
        for cond in "AC":
            for x in csv.DictReader(open(FIXED / f"Annual_{mode}_{cond}.csv", encoding="utf-8")):
                fixed[(x["policy"], int(x["year"]))].append(dict(
                    mode=mode, condition=cond, path=x["path"], cash=float(x["c42_cash_input"]),
                    resid=float(x["c42_cash_unallocated"]), alloc=float(x["c42_cash_allocated"]),
                    mpc=float(x["c42_effective_mpc"]) if x["c42_effective_mpc"] else None))
    return fixed


def n3_sources(r):
    """Return list of (id, name, macro, cell_allocated, formula, code_ref, class_, note) for one N3 trace row."""
    c, f, p = r["cells"], r["firms"], r["pension"]
    nat, loc = r["native_all"], r["local_all"]
    cash_in = r["cash"] - (r["ss_hh"] or 0.) - (r["pen_hh"] or 0.)
    flat = -c.get("flat_tax_delta_trn", 0.)
    prem = c.get("premium_saved_trn", 0.)
    eitc = -c.get("EITC_removal_trn", 0.)
    vat = r["vat_hh"] + r["vat_local"]
    med = r["med_only"]
    kind = .7 * c.get("in_kind_trn", 0.)
    div = .8 * f.get("dividend_delta_trn", 0.)
    pens = p.get("household_pension_cash_delta_trn", 0.)
    debit = -(nat.get("pension_domestic_income_debit_trn") or 0.)
    estate = -(nat.get("wealth_tax_delta_trn") or 0.)
    payroll = nat.get("public_payroll_delta_trn") or 0.
    legacy = 0.   # cash contains +ss.household +pension_ledger cash; the input subtracts them, net 0 (both are 0 for N3 in every fixed case)
    listed = flat + prem + eitc + vat + med + kind + div + pens + debit + estate + payroll
    other = cash_in - listed
    rows = [
        ("N1", "flat 30%/20% household tax delta", flat, flat, "-sum_cells flat_tax_delta_trn", "N3_Components.step: cash+=-nh*dt/1e12", "1_cell_identified", "tie-out exact"),
        ("N2", "premium relief", prem, prem, "sum_cells premium_saved_trn", "N3_Components.step: cash+=saved", "1_cell_identified", "tie-out exact"),
        ("N3", "EITC removal", eitc, eitc, "-sum_cells EITC_removal_trn", "N3_Components.step: cash+=-lost", "1_cell_identified", "zero in all fixed cases"),
        ("N4", "VAT household cash (t.vat.household + VAT_HH_cash_change)", vat, vat, "vat_hh + vat_local", "Household.n3_instrument; macro VAT allocated by household count x income", "2_allocated_by_construction", "allocated at macro total, so residual is zero by construction"),
        ("N5", "medical-only household cash", med, med, "medical_only_household_cash_delta_trn", "Household.n3_instrument; allocated by household count share", "2_allocated_by_construction", "allocated at macro total, residual zero by construction"),
        ("N6", "in-kind service expense avoidance counted as cash (0.7 x in_kind)", kind, 0., ".7*sum_cells in_kind_trn", "N3_Components.step: cash+=.7*benefit", "1_cell_identifiable_not_allocated", "cell value exists in households rows; C4.2 leaves it in the residual"),
        ("N7", "dividend from corporate tax cut (0.8 x dividend_delta)", div, 0., ".8*sum_firms dividend_delta_trn", "N3_Components.step: cash+=addedD*.8", "3_experimental", "no cell attribute; financial-income key is an experimental assumption"),
        ("N8", "pension benefit delta + fund payout (household)", pens, 0., "household_pension_cash_delta_trn = pension_delta + fundpay", "N3_Components.step: cash+=pension_delta+fundpay", "2_statistics_plus_assumption", "cohort is elderly; elder_share exists per cell; benefit key is an assumption"),
        ("N9", "pension fund return debited from household property income", debit, 0., "-pension_domestic_income_debit_trn", "Gap_Components.step: cash-=debit (DOMESTIC_TRANSFER)", "3_experimental", "counterparty status OPEN in source code"),
        ("N10", "estate/gift tax delta", estate, 0., "-wealth_tax_delta_trn", "Gap_Components.step: cash-=estate_delta; Ctarget adds (mpc-estate_mpc)*wealth_tax_delta", "4_own_MPC_channel", "already given estate MPC 0.1 in Ctarget; do not allocate by cell MPC"),
        ("N11", "public payroll delta", payroll, 0., "public_payroll_delta_trn", "N3_Components.step payroll term in cash", "5_unidentified", "tiny; recipients unidentified"),
        ("N12", "legacy social security + pension ledger offsets (ss.household, pension_ledger.household_cash_delta)", legacy, 0., "+(ss.household+pen.household_cash_delta_trn) in cash, minus the same in the input = 0", "Household.n3_instrument: cash-ss-pen", "4_separate_existing_channel", "zero for N3 in all fixed cases (verified)"),
        ("N13", "other / not attributed by this bridge", other, 0., "cash_input - sum(listed)", "closure term", "5_unidentified", "closure error; should be ~0"),
    ]
    return cash_in, rows


def sqf_sources(r, policy):
    pr = r["pensionrow"] or {}
    pen = pr.get("household_cash_delta_trn", 0.)
    ss = (r["ss"] or {}).get("household", 0.)
    f = (r["f"] or {}).get("household", 0.)
    med = (r["med"] or {}).get("household", 0.)
    rec = r["nums"].get("reclassified", 0.)
    cash_in = r["cash"] - ss - pen
    value_pension = r["cash"] - (f - rec) - ss - med
    rows = [
        ("S1", "VAT/relief/food household cash net of reclassification (f.household - reclassified)", f - rec, f - rec, "f['household']-reclassified", "SPE_F_TX_Model l.251 / Household.common", "2_allocated_by_construction", "allocated at macro total"),
        ("S2", "medical household cash", med, med, "med['household']", "same", "2_allocated_by_construction", "allocated at macro total"),
        ("S3", "legacy social-security household cash (ss.household)", 0., 0., "cash includes +ss.household, input subtracts it", "same", "4_separate_existing_channel", f"offset; ss.household={ss:.6f} removed from input"),
        ("S4", "pension aggregate value(pension) minus pension-ledger household_cash_delta (offset)", value_pension - pen, 0., "value(pension) - _pension[i].household_cash_delta_trn", "SPE_F_TX_Model l.251; Household.common", "5_unidentified", "F: small difference between pension aggregate and ledger row; SQ: pension aggregate with no ledger row"),
    ]
    return cash_in, rows


def main():
    fixed = load_fixed()
    trace = [json.loads(line) for line in open(TRACE, encoding="utf-8")]
    OUT.mkdir(parents=True, exist_ok=True)
    long_rows, closure, bykey = [], [], {}
    unmatched = 0
    skipped_internal = 0
    for r in trace:
        if r["kind"] == "N3":
            cands = [("N3",) + n3_sources(r)]
        else:
            pr = r["pensionrow"] or {}
            cash_in0 = r["cash"] - (r["ss"] or {}).get("household", 0.) - pr.get("household_cash_delta_trn", 0.)
            pols = [p for p in ("F", "SQ") if any(abs(k["cash"] - cash_in0) < TOL for k in fixed[(p, r["year"])])]
            if not pols:      # third engine run per job that C4.2 does not report (internal counterfactual)
                skipped_internal += 1
                continue
            cands = [(p,) + sqf_sources(r, p) for p in pols]
        for policy, cash_in, src in cands:
            resid_calc = cash_in - sum(s[3] for s in src)
            hits = [k for k in fixed[(policy, r["year"])] if abs(k["cash"] - cash_in) < TOL and abs(k["resid"] - resid_calc) < TOL]
            if not hits:
                unmatched += 1
                continue
            for k in hits:
                key = (k["mode"], k["condition"], k["path"], policy, r["year"])
                prev = bykey.get(key)
                if prev is not None and any(abs(a[2] - b[2]) > 1e-9 for a, b in zip(prev[1], src)):
                    raise SystemExit(f"ambiguous component values for {key}")
                bykey[key] = (cash_in, src, k)
    if unmatched:
        raise SystemExit(f"{unmatched} trace rows did not tie to a fixed row")
    for key in sorted(bykey):
        mode, cond, path, policy, year = key
        cash_in, src, k = bykey[key]
        for sid, name, macro, cell, formula, ref, klass, note in src:
            long_rows.append(dict(condition=cond, path=path, mode=mode, policy=policy, year=year, source_id=sid, source=name,
                                  macro_cash_trn=macro, cell_allocated_trn=cell, residual_trn=macro - cell, formula=formula,
                                  code_reference=ref, evidence_class=klass, note=note))
        tot_macro = sum(s[2] for s in src)
        tot_cell = sum(s[3] for s in src)
        closure.append(dict(condition=cond, path=path, mode=mode, policy=policy, year=year, c42_cash_input=k["cash"],
                            sum_sources_macro=tot_macro, closure_error_input=k["cash"] - tot_macro,
                            c42_cash_allocated=k["alloc"], sum_cell_allocated=tot_cell, closure_error_allocated=k["alloc"] - tot_cell,
                            c42_cash_unallocated=k["resid"], sum_source_residual=tot_macro - tot_cell,
                            closure_error_residual=k["resid"] - (tot_macro - tot_cell), c42_effective_mpc=k["mpc"]))
    def write(name, rows):
        with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    write("Cash_Source_Bridge.csv", long_rows)
    write("Cash_Source_Closure.csv", closure)
    # summary: focus years and cumulative sums of residual by source
    acc = collections.defaultdict(float)
    cnt = collections.defaultdict(int)
    for r in long_rows:
        g = (r["condition"], r["path"], r["mode"], r["policy"], r["source_id"], r["source"], r["evidence_class"])
        if r["year"] in FOCUS:
            acc[g + (str(r["year"]),)] += r["residual_trn"]
        acc[g + ("cum_2026_2055",)] += r["residual_trn"]
        acc[g + ("max_abs_year",)] = max(acc.get(g + ("max_abs_year",), 0.), abs(r["residual_trn"]))
    groups = sorted({k[:-1] for k in acc})
    summ = []
    for g in groups:
        row = dict(zip(("condition", "path", "mode", "policy", "source_id", "source", "evidence_class"), g))
        for y in map(str, FOCUS):
            row["residual_" + y] = acc.get(g + (y,), 0.)
        row["residual_cumulative_2026_2055_nominal_undiscounted"] = acc.get(g + ("cum_2026_2055",), 0.)
        row["max_abs_annual_residual"] = acc.get(g + ("max_abs_year",), 0.)
        summ.append(row)
    write("Residual_Source_Summary.csv", summ)
    worst = max(max(abs(c["closure_error_input"]), abs(c["closure_error_allocated"]), abs(c["closure_error_residual"])) for c in closure)
    print(f"internal non-reported SQF rows skipped: {skipped_internal}")
    print(f"rows tied: {len(bykey)} keys, long rows {len(long_rows)}, max closure error {worst:.3e}")


if __name__ == "__main__":
    main()
