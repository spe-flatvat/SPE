"""Use the fixed annual extractor, adding the independently executed anchor."""
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

runs, claude, output = map(Path,sys.argv[1:])
tags={"IQ0":("SQ","P0_ALL_OFF"),"IF0":("F","P0_ALL_OFF"),"IN0":("N3","P0_ALL_OFF"),
      "FLN":("F","D1_CLR_LINEAGE"),"DF":("F","D3_CLR_AND_WAIVER")}
with TemporaryDirectory() as path:
    temporary=Path(path)
    case=temporary/"cases.csv"
    with case.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(["case","policy","profile","label"])
        for tag,(policy,profile) in tags.items():
            source=runs/tag
            if (source/"Kernel_ON_Annual.csv").exists():
                w.writerow([tag,policy,profile,tag])
                (temporary/("X_"+tag)).symlink_to(source.resolve(),target_is_directory=True)
    subprocess.run([sys.executable,"-B",str(claude/"Code/annual.py"),str(temporary),str(temporary),str(case)],check=True)
    with (temporary/"Annual_Comparison.csv").open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        rows=list(reader)
        fields=reader.fieldnames
    for tag,(policy,profile) in tags.items():
        source=runs/tag/"Kernel_ON_Annual.csv"
        if not source.exists(): continue
        with source.open(newline="",encoding="utf-8") as f:
            anchor=next(x for x in csv.DictReader(f) if x["year"]=="2026")
        names={"gdp_nominal":"gdp_nominal","gdp_real":"real_gdp","hh_disposable_accrual":"HH_disposable",
               "hh_cash_income_Yd":"HH_Yd","hh_cash_resource":"HH_cash_resource",
               "hh_consumption":"HH_consumption","nfc_capex":"NFC_capex","nominal_tax":"nominal_tax","gov_debt_gg":"gg_debt"}
        rows.append(dict(case=tag,policy=policy,profile=profile,year=2026,
                         **{k:anchor.get(v,"") for k,v in names.items()}))
with output.open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(rows,key=lambda r:(r["case"],int(r["year"]))))
