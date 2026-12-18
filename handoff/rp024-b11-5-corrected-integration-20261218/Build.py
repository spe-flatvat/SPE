"""Integrate pinned B11-4 and F1 outputs without starting a native model."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
from textwrap import dedent

MODES = ("B113_uniform", "B113_reallocation")
ROUTE = "A_NEGATIVE_M05"
GROUPS = ("Investment", "Allocation", "Fiscal", "Recovery")


def seal_inputs(root):
    lines = (root / "SHA256SUMS.txt").read_text().splitlines()
    for line in lines:
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    with (root / "Manifest.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            assert (root / row["path"]).stat().st_size == int(row["bytes"]), row["path"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("base","fix","b10","out"):
        p.add_argument("--"+n,type=Path,required=True)
    args = p.parse_args()
    old, corrected, b10, out = (getattr(args,n).resolve() for n in ("base","fix","b10","out"))
    for root in (old, corrected, b10):
        seal_inputs(root)
    sys.path.insert(0,str(old))
    import Analyze as A
    import Integrate as I
    import UI

    def same(a,b):
        try:
            return float(a)==float(b)
        except (TypeError,ValueError):
            return ("" if a is None else str(a)) == ("" if b is None else str(b))

    def write(path, rows, original=None):
        rows = list(rows)
        if original is None:
            return A.write(path,rows)
        prior = A.read(original)
        assert len(prior)==len(rows)
        fields = list(prior[0])
        lines = []
        for before, after in zip(prior,rows,strict=True):
            assert A.key(before)==A.key(after) if "policy" in before and "year" in before else True
            lines.append({n:before[n] if same(before[n],after.get(n)) else after.get(n) for n in fields})
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("w",newline="") as f:
            w=csv.DictWriter(f,fields,lineterminator="\n")
            w.writeheader()
            w.writerows(lines)

    fixed={}
    for label,name in (("base","Annual_A_NEGATIVE_M05_OFF.csv"),("b9","Annual_A_NEGATIVE_M05_B9.csv"),
                       ("capital","Capital_A_NEGATIVE_M05_OFF.csv")):
        fixed.update({(label,A.key(r)):r for r in A.read(b10/name)})
    analyzer=(old/"Analyze.py").read_text()
    projection=compile(dedent(analyzer[analyzer.index("            cast={name:g(name)"):
                                      analyzer.index("            annual.append(y)")]),"B11-4 Analyze.py projection","exec")
    cases=json.loads((old/"Cases.json").read_text())
    projected={}
    prices=[]
    compared=0
    fix_comparison={(r["mode"],r["risk"],r["year"]):r for r in A.read(corrected/"Comparison.csv")}
    for mode in MODES:
        native={A.key(r):r for r in A.read(corrected/f"Native_Annual_{mode}.csv")}
        assert len(native)==120 and all(r["policy"]=="N3" and r["condition"]=="A" for r in native.values())
        q=cases[mode]
        for k,r in native.items():
            ident=(mode,k[2],k[-1])
            year=int(k[-1])
            initial=year==2026
            g=lambda n:A.val(r,n)
            a=lambda n:A.val(r,"b5_b10_"+n)
            prior_gdp=580. if initial else A.val(native[(*k[:-1],str(year-1))],A.GDP)
            scope=dict(vars(A),**{"r":r,"case":mode,"g":g,"a":a,"q":q,"k":k,"initial":initial,"prior_gdp":prior_gdp,
                                  "k0":580*q["k"],"fixed":fixed,"ordered":dict(zip(A.KEY,k),case=mode),
                                  "conv":r["resolution_converged"]=="True","transfer":a("allocation_transfer")})
            exec(projection,scope)
            y=scope["y"]
            for n,v in y.items():
                if n+"_after" in fix_comparison[ident]:
                    assert same(v,fix_comparison[ident][n+"_after"]),(ident,n)
                    compared+=1
            fpath=corrected/"Fiscal"/f"{mode}__{ROUTE}__{k[2]}.csv"
            fiscal=next(f for f in A.read(fpath) if f["scope"]=="CENTRAL" and f["year"]==k[-1])
            y.update(mode=mode,provenance="F1_FIXED_INDEPENDENTLY_CHECKED",ordinary_issuance=fiscal["ordinary_issuance"],
                     central_frame_cap=fiscal["frame_cap_nominal"],
                     central_frame_gdp_ratio=A.val(fiscal,"frame_cap_nominal")/g("nominal_gdp_trn"),
                     price_index=y["last_price_index"],supply_binding=None if initial else int(y["binding"]=="SUPPLY"))
            projected[mode,k]=y
            prices.append(dict(mode=mode,**dict(zip(A.KEY,k)),inherited_price=y["inherited_core_price"],
                               realized_deflator=g(A.PRICE),inflation_pct=y["inflation_pct"],
                               contract_price=A.num(r,"b5_b7_contract_price"),
                               finance_price_factor=A.num(r,"b5_b7_finance_price_factor")))
    A.write(out/"F1_Price.csv",prices)
    worlds={}
    for path in sorted((old/"Annual").glob("*.csv")):
        rows=A.read(path)
        for r in rows:
            key=r["mode"],A.key(r)
            assert key not in worlds
            worlds[key]=dict(r,**projected.get(key,{}))
    assert len(projected)==240 and set(projected)<=set(worlds)
    target={k:r for k,r in worlds.items() if k[0] in MODES}
    assert len(target)==2160
    expected={(m,(route[:1],route[2:],risk,policy,str(y))) for m in MODES for route in I.ROUTES
              for risk in I.RISKS for policy in A.POLICIES for y in range(2026,2056)}
    assert set(target)==expected
    for (mode,k),r in target.items():
        assert r["converged"] in (True,"True")
        if k[-1]=="2026":
            assert (float(r[A.GDP]),float(r["nominal_gdp_trn"]))==(580,600)
        if (mode,k) in projected:
            sq=worlds[mode,(*k[:3],"SQ",k[-1])]
            assert same(r["legacy_demand_core"],sq["legacy_demand_core"])
    # Write the exact base projection separately before recalculating dependent comparison fields.
    base_fields=[n for n in next(iter(target.values())) if "_vs_" not in n and not n.startswith(
        ("peacetime_level_","crisis_gap_change_","apparent_")) and not n.endswith("_recovery_ratio")]
    for mode in MODES:
        for route in I.ROUTES:
            for risk in I.RISKS:
                keys=[k for k in sorted(target) if k[0]==mode and k[1][:3]==(route[:1],route[2:],risk)]
                A.write(out/"Annual_Source"/f"{route}__{mode}__{risk}.csv",
                        ({n:target[k].get(n) for n in base_fields} for k in keys))
    for name in GROUPS:
        for path in sorted((old/name).glob("*.csv")):
            f=corrected/name/path.name
            dest=out/name/path.name
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not f.exists():
                shutil.copyfile(path,dest)
                continue
            after={(*A.key(r),r.get("scope")):r for r in A.read(f)}
            before=A.read(path)
            assert len(after)==sum(r["policy"]=="N3" for r in before)
            rows=[]
            for row in before:
                k=(*A.key(row),row.get("scope"))
                if k in after:
                    v=after.pop(k)
                    row=dict(row,**v)
                    if "provenance" in row:
                        row["provenance"]="F1_FIXED_INDEPENDENTLY_CHECKED"
                rows.append(row)
            assert not after
            fields=list(dict.fromkeys([*before[0],*(k for r in rows for k in r)]))
            with dest.open("w",newline="") as stream:
                writer=csv.DictWriter(stream,fields,lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    body=(old/"Integrate.py").read_text()
    start=body.index("    summary=[]\n    groups=")
    end=body.index('    write(out/"Provenance.csv"',start)
    def generated_write(path,rows):
        source=old/path.relative_to(out)
        if path.parent.name=="Annual":
            if not source.exists():
                assert not rows
                return
            write(path,rows,source)
        else:
            A.write(path,rows)
    exec(compile(dedent(body[start:end]),"B11-4 Integrate.py aggregation","exec"),
         dict(vars(I),worlds=worlds,out=out,write=generated_write))
    A.write(out/"Provenance.csv", (dict(mode=m,condition=k[0],path=k[1],risk=k[2],policy=k[3],
                years=30,source="F1_876c7e14" if (m,k) in projected else "B11-4_3357cf16")
                for m,k in sorted(target) if k[-1]=="2026"))
    shutil.copyfile(corrected/"Comparison.csv",out/"F1_Before_After.csv")
    old_summaries=A.read(out/"Series_Summary.csv")
    audit=[]
    summary_index={(r["mode"],r["condition"],r["path"],r["risk_case"],r["policy"]):r for r in old_summaries}
    for mode in MODES:
        above=0
        losses=0.
        for (m,k),r in target.items():
            if m!=mode or k[2]=="BACKGROUND" or k[3]!="N3":
                continue
            gap=float(r[A.GDP])-float(target[m,(*k[:2],"BACKGROUND",k[3],k[-1])][A.GDP])
            above+=gap>1e-7
            losses+=max(0.,-gap)
        rows=[r for k,r in summary_index.items() if k[0]==mode and k[-1]=="N3" and k[3]!="BACKGROUND"]
        assert above==sum(int(r["own_above"]) for r in rows)
        assert abs(losses-sum(float(r["loss_only"]) for r in rows))<1e-9
        assert (above,round(losses,2))==dict(zip(MODES,((105,2881.96),(119,2673.19))))[mode]
        audit.append(dict(mode=mode,n3_above=above,n3_loss_only=losses))
    count_unchanged=0
    for path in (out/"Annual_Source").glob("*.csv"):
        before={A.key(r):r for r in A.read(old/"Annual"/path.name)}
        for r in A.read(path):
            if (r["mode"],A.key(r)) not in projected:
                assert all(v==before[A.key(r)].get(n,"") for n,v in r.items()),(path,A.key(r))
                count_unchanged+=1
    assert count_unchanged==1920
    UI.MODELS[MODES[0]]="B11-5 一律納入・F1修正"
    UI.MODELS[MODES[1]]="B11-5 更新投資優先・F1修正"
    UI.build(out,b10/"Comparison.html")
    html=out/"Comparison.html"
    page=html.read_text().replace("B11-4","B11-5")
    page=page.replace("B11の資金枠は仮設です。","B11-5はF1修正済み8系列と固定B11-4の64系列を使用します。N3の危機GDPが平時を上回る年は残ります。資金枠・中立0.9・納入率は仮設で、資金源は未特定です。出典と固定コミットは報告書に収録しています。")
    html.write_text(page)
    info=dict(series=72,years=2160,corrected=240,retained=count_unchanged,common_numeric_cells=compared,
              native_series=0,n3=audit,summary_rows=len(old_summaries))
    (out/"Integration_Validation.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info))


if __name__=="__main__":
    main()
