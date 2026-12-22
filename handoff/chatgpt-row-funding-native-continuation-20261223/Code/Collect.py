"""Verify and collect only completed native paths."""
import hashlib
from pathlib import Path
import sys

import pandas as pd

TOL = 1e-8
YEARS = list(range(2026, 2056))
CASES = dict(RF_SQ="EF_SQ", RF_F="EF_F", RF_N3="EF_N3", RF_BOTH="EF_BOTH",
             RF_KIND="EF_BOTH", RF_NONE="EF_BOTH", RF_BANK="EF_BOTH",
             RF_BOTH_08="EF_BOTH_08", RF_BOTH_09="EF_BOTH_09", RF_BOTH_5="EF_BOTH", RF_BOTH_30="EF_BOTH")


def read(directory, name):
    return pd.read_csv(directory / (name + ".csv"), float_precision="round_trip", low_memory=False)


def digest(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob("*.csv")}


def collect(runs, old_runs, fixed, out):
    baseline = read(fixed, "Annual").set_index(["case", "year"])
    case_inputs = read(Path(__file__).parent,"Cases").set_index("tag")
    references = read(fixed, "Byte_Identity").query("check == 'REPEAT'")
    checks, byte_rows = [], []
    off, on, repeat = [digest(runs / code) for code in ("RF_BOTH_OFF","RF_BOTH","RF_BOTH_REPEAT")]
    assert off and repeat and on.keys() == repeat.keys()
    assert set(off) == set(references.file) and off == digest(old_runs/"EF_BOTH")
    for status, left, right in (("OFF", dict(zip(references.file,references.reference_sha256)),off),
                                ("REPEAT", on, repeat)):
        for key in sorted(left):
            byte_rows.append(dict(check=status,file=key,expected=left[key],actual=right[key],
                                  match=left[key]==right[key]))
    byte_summary = pd.DataFrame(byte_rows)
    byte_summary.to_csv(out/"Byte_Identity.csv",index=False)
    assert byte_summary.match.all(), byte_summary[~byte_summary.match]

    annual, difference, funding, cohorts, conversions, claims, branches = [], [], [], [], [], [], []
    for case, reference in CASES.items():
        folder = runs/case
        source = read(folder,"Kernel_ON_Annual").set_index("year")
        assert list(source.index) == YEARS, (case,"partial GDP path")
        control = baseline.loc[reference]
        fixed_metrics = [k for k in control if k in source and pd.api.types.is_numeric_dtype(control[k])]
        metrics = source[fixed_metrics].copy()
        for field in fixed_metrics:
            before_issue = control.loc[2026:2038,field].dropna()
            assert source.loc[before_issue.index,field].eq(before_issue).all(), (case,field,"pre-2039")
        credit = read(folder,"Credit_Annual").set_index("year")
        for k in ("demand_nfc","principal_nfc","arrears_nfc_close","approved_nfc","executed_nfc"):
            metrics[k] = credit[k]
        scope = read(folder,"Native_Government_Scopes")
        metrics["uncovered_need"] = scope.groupby("year").funding_uncovered.sum()

        trace = read(folder,"ROW_Funding").set_index("year")
        book = read(folder,"ROW_Bonds")
        conversion = read(folder,"ROW_Export_Conversions")
        journal = read(folder,"External_Finance_Journal")
        external = read(folder,"External_Finance_Annual").set_index("year")
        cash = read(folder,"Cash_Annual").set_index("year")
        statement = read(folder,"accounting_journal").query("sector in ['ROW','HH','NFC']")
        assert list(trace.index) == YEARS[13:]
        assert cash.bop_ca_financed.eq(0.).all()
        assert (trace.hh_cash_debit <= trace.opening_reservation + TOL).all()
        assert (trace.issue <= trace.agreement + TOL).all()
        assert (trace.agreement <= trace[["request","bid"]].min(axis=1) + TOL).all()
        assert (trace.issue-trace.in_kind-trace.hh_cash_debit).abs().le(TOL).all()
        assert (trace.opening_reservation-trace.refund-trace.hh_cash_debit).abs().le(TOL).all()
        assert trace.hh_cash_debit.equals(trace.row_cash_receipt) and trace.hh_cash_debit.equals(trace.nfc_cash_credit)
        assert (trace.row_bond_face-trace.hh_bond_face-trace.nfc_bond_face).abs().le(TOL).all()
        assert book.currency.eq("JPY").all() and book.valuation.eq(0.).all()
        assert (book.maturity-book.origin).eq(5).all()
        assert not book.duplicated(["year","origin","holder"]).any()
        principal_error = book.opening + book.issue - book.principal_paid - book.closing
        coupon_error = book.coupon_arrears_open + book.coupon_accrued - book.coupon_paid - book.coupon_arrears_close
        assert principal_error.abs().le(TOL).all() and coupon_error.abs().le(TOL).all()
        assert (book.principal_paid <= book.principal_due + TOL).all()
        for _, rows in book.groupby(["origin","holder"]):
            rows = rows.sort_values("year")
            assert rows.year.diff().dropna().eq(1).all()
            for start, end in (("opening","closing"),("coupon_arrears_open","coupon_arrears_close")):
                carry = rows[start].iloc[1:].to_numpy() - rows[end].iloc[:-1].to_numpy()
                assert abs(carry).max(initial=0.) <= TOL
        assert (conversion.groupby("year").amount.sum().reindex(trace.index,fill_value=0.)-trace.issue).abs().le(TOL).all()
        assert journal.residual.abs().le(TOL).all()
        for sector, rows in statement.groupby("sector"):
            rows = rows.set_index("year").loc[trace.index]
            deposit = cash["dep_"+sector]
            residual = deposit.diff().loc[trace.index] - rows.cash_net - rows.repayment_net - rows.financing_net
            assert residual.abs().le(TOL).all(), (case,sector,residual.abs().nlargest(3).to_dict())
        if case == "RF_KIND":
            assert trace.hh_cash_debit.eq(0.).all() and trace.issue.gt(0.).any()
        if case in ("RF_NONE","RF_BANK"):
            assert trace[["issue","opening_reservation","coupon_paid","principal_paid"]].eq(0.).all().all()
            for k in fixed_metrics:
                fixed_values = control[k].dropna()
                assert source.loc[fixed_values.index,k].eq(fixed_values).all(), (case,k)
        if case not in ("RF_KIND","RF_NONE","RF_BANK"):
            assert trace.issue.gt(0.).any(), (case,"no funded agreement")

        for k in external:
            metrics[k] = external[k]
        timing = read(folder,"Intraperiod_Accepted").set_index("year")
        assert (timing.loc[trace.index,"r2_excluded_year_end_row_settlement"]-trace.nfc_cash_credit).abs().le(TOL).all()
        for sector, opening_col, opening_table in (
            ("NFC", "opening_nfc_deposit", timing), ("ROW", "row_opening_model_deposit", timing),
            ("HH", "opening_hh_deposit", external),
        ):
            carry = opening_table[opening_col] - cash["dep_"+sector].shift().loc[opening_table.index]
            assert carry.abs().le(TOL).all(), (case, sector, "opening/closing deposits")
        for k in ("closing_nfc_deposit","row_closing_model_deposit","repayment_funds_nfc",
                  "r2_excluded_year_end_row_settlement"):
            metrics[k] = timing[k]
        funding_measures = ["issue","opening_reservation","hh_cash_debit","nfc_cash_credit","in_kind",
                            "row_bond_face","hh_bond_face","nfc_bond_face","coupon_paid","principal_paid",
                            "coupon_overdue","principal_overdue"]
        metrics = metrics.join(trace[funding_measures].reindex(YEARS,fill_value=0.))
        common = [k for k in metrics if k in control and pd.api.types.is_numeric_dtype(metrics[k])]
        difference.append((metrics[common]-control[common]).reset_index().assign(case=case,reference=reference))
        inputs = case_inputs.loc[case]
        annual.append(metrics.reset_index().assign(case=case,reference=reference,
            seed=inputs.seed,wish=inputs.wish,funding_mode=inputs["mode"]))
        funding.append(trace.reset_index().assign(case=case))
        cohorts.append(book.assign(case=case))
        conversions.append(conversion.assign(case=case))
        claims.append(journal.assign(case=case))
        hit = read(folder,"Debt_Solver_2041").query("committed == True")
        assert len(hit)==1
        branches.append(hit.assign(case=case,seed=inputs.seed,wish=inputs.wish,funding_mode=inputs["mode"]))
        checks.append(dict(case=case,status="PASS",years=len(source),issued=trace.issue.sum(),
                           coupons=trace.coupon_paid.sum(),principal=trace.principal_paid.sum(),
                           max_export_residual=journal.residual.abs().max()))
    for name, tables in (("Annual",annual),("Annual_Differences",difference),("Funding",funding),
                         ("Bond_Cohorts",cohorts),("Export_Conversions",conversions),
                         ("Export_Claim_Journal",claims),("Branches_2041",branches)):
        if name in ("Bond_Cohorts","Export_Conversions"):
            tables = [frame for frame in tables if not frame.empty]
        pd.concat(tables,ignore_index=True).to_csv(out/(name+".csv"),index=False)
    pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
    posting_tables = [pd.concat([frame for frame in group if not frame.empty],ignore_index=True)
                      for group in (conversions,cohorts)]
    transaction_journal(*posting_tables).to_csv(out/"Transactions.csv",index=False)


def transaction_journal(conversions, cohorts):
    rows = []

    def record(case, year, origin, event, postings, export_vintage=None):
        if abs(sum(p[1] for p in postings)) > TOL:
            raise ValueError("transaction must preserve total deposits")
        if abs(sum(p[2]-p[3]+p[4]-p[5] for p in postings)) > TOL:
            raise ValueError("transaction must pair financial assets and liabilities")
        for sector, cash, export_a, export_l, bond_a, bond_l in postings:
            rows.append(dict(case=case,year=year,bond_origin=origin,export_vintage=export_vintage,
                             event=event,currency="JPY",sector=sector,
                             cash=cash,export_asset=export_a,export_liability=export_l,
                             bond_asset=bond_a,bond_liability=bond_l))

    for r in conversions.itertuples(index=False):
        q = r.amount
        if r.mode == "CASH":
            record(r.case,r.year,r.year,"CASH_ISSUE",[("HH",-q,0,0,q,0),("ROW",q,0,0,0,q)],r.vintage)
            record(r.case,r.year,r.year,"EXPORT_CASH_SETTLEMENT",
                   [("NFC",q,-q,0,0,0),("ROW",-q,0,-q,0,0)],r.vintage)
        else:
            record(r.case,r.year,r.year,"IN_KIND_EXCHANGE",
                   [("NFC",0,-q,0,q,0),("ROW",0,0,-q,0,q)],r.vintage)
    for r in cohorts.itertuples(index=False):
        q = r.coupon_paid
        if q:
            record(r.case,r.year,r.origin,"COUPON_CASH",[(r.holder,q,0,0,0,0),("ROW",-q,0,0,0,0)])
        q = r.principal_paid
        if q:
            record(r.case,r.year,r.origin,"REDEMPTION_CASH",[(r.holder,q,0,0,-q,0),("ROW",-q,0,0,0,-q)])
    return pd.DataFrame(rows)


if __name__ == "__main__":
    collect(*map(Path,sys.argv[1:]))
