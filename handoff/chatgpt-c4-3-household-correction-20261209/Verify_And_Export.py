"""Verify the fixed comparison and export the actual fiscal input rows."""
import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

C42 = "cd7590c2c0de40004ffb61b87a5cb225a7f29020"
CLAUDE = "42e4a1c7228ac8e6b838ee400e1a6bd1dbe2acdb"
AUDIT = "handoff/claude-c4-2-cash-allocation-audit-20261209/"
BASE = "handoff/chatgpt-c4-2-household-distribution-20261208/"
FIELDS = ("condition","path","policy","year")
COMPARE = ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb",
           "conditional_debt","conditional_balance","c42_cash_input","c42_cash_unallocated")
GFS = ("nominal_gdp","primary_revenue","primary_expenditure","income_tax","corporate_tax",
       "consumption_tax","other_tax","pb","conditional_balance","conditional_opening_debt","conditional_opening_assets",
       "conditional_interest_paid","conditional_interest_received","conditional_new_issuance_cap",
       "conditional_debt","conditional_assets","conditional_net_issuance")


def key(row):
    return tuple(row[f] for f in FIELDS)


def csv_bytes(data):
    return list(csv.DictReader(io.StringIO(data.decode())))


def read(path):
    return csv_bytes(path.read_bytes())


def dump(path, rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fields,lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def indexed(rows):
    result={key(r):r for r in rows}
    if len(rows)!=len(result):
        raise ValueError("Duplicate case, path, policy and year")
    return result


def main(repo, runtime, out):
    receipts=[]
    counts=Counter()

    def blob(pin,path):
        data=subprocess.check_output(["git","-C",str(repo),"show",pin+":"+path])
        receipts.append(dict(commit=pin,path=path,bytes=len(data),
                             sha256=hashlib.sha256(data).hexdigest()))
        return data

    def check(label,value):
        if not value:
            raise ValueError(label)
        counts[label]+=1

    def near(a,b):
        return math.isclose(float(a),float(b),rel_tol=2e-11,abs_tol=1e-8)

    manifest={x["path"]:x for x in csv_bytes(blob(CLAUDE,AUDIT+"Manifest.csv"))}
    for name in ("Code/Household_audit.py","Code/Household_audit.diff","Code/Cash_Source_Bridge.py",
                 "Results/Sensitivity.csv","Report.md","Work_Implementation_Handoff.md"):
        data=blob(CLAUDE,AUDIT+name)
        ref=manifest[name]
        check("Claude_original_bytes",len(data)==int(ref["bytes"]) and hashlib.sha256(data).hexdigest()==ref["sha256"])
    closure=[]
    fixed={}
    for prefix in ("Annual","C5"):
        for mode,label in (("REPORT_ONLY","COMMON_CELL"),("NONE","NONE")):
            for condition in "AC":
                file=f"{prefix}_{label}_{condition}.csv"
                original=blob(C42,BASE+file)
                calculated=(out/f"{prefix}_{mode}_{condition}.csv").read_bytes()
                normalized=calculated.replace(b"REPORT_ONLY",b"COMMON_CELL")
                old,new=csv_bytes(original),csv_bytes(normalized)
                check("fixed_control_columns",old[0].keys()==new[0].keys())
                old_map,new_map=indexed(old),indexed(new)
                check("fixed_control_keys",old_map.keys()==new_map.keys())
                numeric_differences=[]
                for k in old_map:
                    for column,value in old_map[k].items():
                        observed=new_map[k][column]
                        if value!=observed:
                            check("fixed_control_numeric_tolerance",near(value,observed))
                            numeric_differences.append(abs(float(value)-float(observed)))
                check("fixed_control_values",True)
                closure.append(dict(file=file,byte_equal_as_written=original==calculated,
                                    byte_equal_after_mode_alias=original==normalized,
                                    numeric_differences=len(numeric_differences),
                                    max_abs_difference=max(numeric_differences,default=0)))
                if prefix=="Annual" and label=="COMMON_CELL":
                    fixed.update(indexed(old))
    for condition,path in (("C","NEGATIVE_M05"),("C","BASE_1PCT"),("A","NEGATIVE_M05")):
        name=f"Cells_COMMON_CELL_{condition}_{path}.csv"
        old=blob(C42,BASE+name)
        new=(out/name.replace("COMMON_CELL","REPORT_ONLY")).read_bytes()
        if old!=new:
            expected,observed=csv_bytes(old),csv_bytes(new)
            check("control_cell_shape",len(expected)==len(observed))
            for a,b in zip(expected,observed,strict=True):
                check("fixed_control_cell_values",a.keys()==b.keys() and all(
                    a[k]==b[k] or near(a[k],b[k]) for k in a))
        closure.append(dict(file=name,byte_equal_as_written=old==new,byte_equal_after_mode_alias=old==new))
    corrected=indexed([r for c in "AC" for r in read(out/f"Annual_AC01_AC07_{c}.csv")])
    check("720_unique_identical_keys",len(corrected)==720 and corrected.keys()==fixed.keys())
    compared=[]
    for k,r in corrected.items():
        f=fixed[k]
        delta={n:float(r[n])-float(f[n]) for n in COMPARE}
        if r["policy"]!="N3":
            # Scenario label is the only allowed value change for SQ/F.
            check("SQ_F_unchanged",all(r[n]==f[n] or near(r[n],f[n]) for n in f if n!="scenario"))
        compared.append(dict(zip(FIELDS,k), **{"fixed_"+n:f[n] for n in COMPARE},
                             **{"corrected_"+n:r[n] for n in COMPARE},
                             **{"delta_"+n:v for n,v in delta.items()}))
    dump(out/"C42_C43_Comparison.csv",compared)
    cash=read(out/"Cash_Sources.csv")
    for r in cash:
        if r["policy"]=="N3":
            mode=r["case"].split("__",1)[0]
            if mode not in ("AC07","AC01_AC07"):
                check("VAT_replacement_disabled",float(r["vat_replaced"])==0)
            if mode not in ("AC01","AC01_AC07"):
                check("in_kind_allocation_disabled",float(r["in_kind_allocated"])==0)
            else:
                check("in_kind_allocation_matches_source",near(r["in_kind"],r["in_kind_allocated"]))
    byvariant={}
    for mode,ref_mode in (("AC01","AINKIND"),("AC07","AVATNET")):
        rr=indexed([r for path in sorted(out.glob(f"Annual_{mode}__*.csv")) for r in read(path)])
        check("representative_270_"+mode,len(rr)==270)
        byvariant[ref_mode]=rr
    ref=csv_bytes(blob(CLAUDE,AUDIT+"Results/Sensitivity.csv"))
    differences=[]
    for r in ref:
        if r["case"] not in byvariant or not r["year"].isdigit():
            continue
        v=byvariant[r["case"]][key(r)]
        vals={k:float(v[k])-float(r[k]) for k in ("real_gdp_trn","tax_revenue_trn","pb")}
        differences.append(dict(zip(FIELDS,key(r)),reference_mode=r["case"].split("__",1)[0],**{"delta_"+k:x for k,x in vals.items()}))
    check("Claude_representative_comparison_nonempty",bool(differences))
    dump(out/"Claude_Comparison.csv",differences)
    for mode,expected,label in (("AC01_AC07",corrected,""),("REPORT_ONLY",fixed,"_FIXED")):
        gfs=[]
        for folder in sorted((runtime/mode/"gfs").iterdir()):
            path, separator, policy=folder.name.partition("_COMMON_05_")
            if not separator:
                continue
            for r in read(folder/"Annual.csv"):
                if r["condition"] not in "AC" or r["scope"] not in ("CENTRAL","GENERAL_GOVERNMENT"):
                    continue
                k=(r["condition"],path,policy,r["year"])
                if r["scope"]=="GENERAL_GOVERNMENT":
                    for field in ("pb","conditional_balance","conditional_debt"):
                        check("actual_GFS_matches_published_"+field,near(r[field],expected[k][field]))
                gfs.append(dict(condition=r["condition"],path=path,policy=policy,year=r["year"],
                                scope=r["scope"],**{field:r[field] for field in GFS}))
        check("GFS_1440_unique",len(gfs)==len({(*key(r),r["scope"]) for r in gfs})==1440)
        for condition in "AC":
            dump(out/f"GFS{label}_{condition}.csv",[r for r in gfs if r["condition"]==condition])
    internal=[]
    fields=("year","PB_trn","interest_trn","SFA_trn","debt_begin_trn","debt_end_trn",
            "assets_begin_trn","assets_end_trn","new_cash_borrowing_trn","cash_debt_redemption_trn",
            "asset_draw_trn","asset_addition_trn")
    for mode in ("AC01_AC07","REPORT_ONLY"):
        for path in sorted((runtime/mode/"traces/COMMON_05").glob("*/C4_Fiscal_Trace.json")):
            condition,route=path.parent.name.split("_",1)
            for row in json.loads(path.read_bytes())["partial"]:
                internal.append(dict(mode=mode,condition=condition,path=route,
                                     **{k:row.get(k) for k in fields}))
    check("N3_reference_480_rows",len(internal)==480)
    dump(out/"N3_Internal_Reference.csv",internal)
    for condition in "AC":
        dump(out/f"C42_C43_Comparison_{condition}.csv",[r for r in compared if r["condition"]==condition])
    (out/"C42_C43_Comparison.csv").unlink()
    body=['<!doctype html><meta charset=utf-8><title>C4.3 comparison</title>',
          '<h1>C4.3 · 2055</h1><p>Nominal trillion yen except real GDP.</p><table>',
          '<tr><th>Condition<th>Path<th>Policy<th>Δ real GDP<th>Δ tax<th>Δ PB</tr>']
    for r in compared:
        if r["year"]=="2055":
            body.append('<tr>'+''.join(f'<td>{r[k]}' for k in FIELDS[:3])+''.join(
                f'<td>{r["delta_"+k]:.6f}' for k in ("real_gdp_trn","tax_revenue_trn","pb"))+'</tr>')
    (out/"C43_Comparison.html").write_text("\n".join(body+['</table>']),encoding="utf-8")
    (out/"Stage1_Verification.json").write_text(json.dumps(
        dict(status="PASS",checks=dict(counts),fixed_comparison=closure,
             comparable_Claude_rows=len(differences),
             Claude_max_abs={k:max(abs(r["delta_"+k]) for r in differences)
                             for k in ("real_gdp_trn","tax_revenue_trn","pb")},inputs=receipts),
        indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for option in ("repo","runtime","output"):
        p.add_argument("--"+option,type=Path,required=True)
    a=p.parse_args()
    main(a.repo,a.runtime,a.output)
