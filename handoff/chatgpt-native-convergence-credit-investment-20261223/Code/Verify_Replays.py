"""Verify representative OFF/ON and in-kind replay byte and accounting identities."""
import csv
import hashlib
import sys
from pathlib import Path

import pandas as pd

new, old, out = map(Path,sys.argv[1:])
comparisons = {"N3_OFF":"WC_OFF","N3_REPEAT":"WC_ROW_BOTH","N3_KIND":"WC_KIND"}


def identities(p):
    cash = pd.read_csv(p/"Cash_Annual.csv")
    bs = pd.read_csv(p/"Balance_Sheets.csv")
    bs = bs[bs.instrument.isin(("DEP","LOAN","BOND","FUND"))].groupby(["year","instrument"])[
        ["close_asset","close_liability"]].sum()
    c = pd.read_csv(p/"Credit_Annual.csv").query("year > 2026")
    t = pd.read_csv(p/"Intraperiod_Accepted.csv").set_index("year")
    j = pd.read_csv(p/"accounting_journal.csv").query("sector == 'NFC'").set_index("year").loc[t.index]
    return {
        "deposit counterpart":bs.close_asset-bs.close_liability,
        "zero BOP automatic finance":cash.bop_ca_financed,
        "bank execution bounded by approval":(c.executed_nfc-c.approved_nfc).clip(lower=0),
        "principal bounded by resources":(t.principal_paid_nfc-t.repayment_funds_nfc).clip(lower=0),
        "principal bounded by contract":(t.principal_paid_nfc-t.contract_total_due_nfc).clip(lower=0),
        "NFC deposit flow":t.closing_nfc_deposit-t.opening_nfc_deposit-j.cash_net-j.repayment_net-j.financing_net,
    }


def hashes(p):
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.glob("*.csv")}


with (out/"Replay_Byte_Identity.csv").open("w",newline="") as handle:
    w=csv.writer(handle)
    w.writerow(["case","fixed_input_case","file","reference_sha256","new_sha256","match"])
    results=[]
    for case,ref in comparisons.items():
        a,b=hashes(old/ref),hashes(new/case)
        assert a and set(a)==set(b)
        for name in sorted(a):
            assert a[name]==b[name],(case,name)
            w.writerow([case,ref,name,a[name],b[name],True])
        for key,x in identities(new/case).items():
            limit=0. if key.startswith("zero BOP") else 1e-8
            m=float(x.abs().max())
            assert x.notna().all() and m<=limit,(case,key,m)
            results.append((case,key,len(x),m,limit,True))
        print(case,len(a),"native CSV bytes match")
pd.DataFrame(results,columns=["case","check","rows","max_abs","tolerance","pass"]).to_csv(
    out/"Native_Checks.csv",index=False)
