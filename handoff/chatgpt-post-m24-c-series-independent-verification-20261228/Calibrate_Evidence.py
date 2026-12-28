"""Recompute SNA annual payout ratios under three income definitions."""
import csv, hashlib,sys
from pathlib import Path
source,out=map(Path,sys.argv[1:])
data=source.read_bytes()
r={x["item"]:float(x["value_trn"]) for x in csv.DictReader(data.decode().splitlines()) if x["sector"]=="NFC"}
payout=r["div"]+r["withdraw"]
pre_tax=r["os_net"]+r["prop_rec"]-(r["prop_paid"]-payout)
experiments=[
    ("enterprise_income_less_all_current_taxes", pre_tax-r["tax_all"]),
    ("enterprise_income_less_income_tax", pre_tax-r["tax_income"]),
    ("enterprise_income_less_all_taxes_and_receivable_reinvested_FDI", pre_tax-r["tax_all"]-r["fdi_re_rec"]),
]
with out.open("w",newline="") as o:
    w=csv.writer(o,lineterminator="\n")
    w.writerow(["record","dividends_plus_withdrawals","enterprise_income_before_adjustments","denominator","ratio","input_size","input_sha256"])
    for label,base in experiments:
        w.writerow([label,payout,pre_tax,base,payout/base,len(data),hashlib.sha256(data).hexdigest()])
