"""Independent fixed-diagnostic aggregation and workbook checks."""
import ast
import csv
import hashlib
import itertools
import math
import re
from pathlib import Path

import openpyxl
import pandas as pd


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    fixed, out = Path("fixed"), Path("delivery")
    index = pd.read_csv(fixed / "Manifest.csv").set_index("path")
    obtained = []
    for path in sorted(fixed.rglob("*")):
        if path.is_file() and path.name != "Manifest.csv":
            rel = path.relative_to(fixed).as_posix()
            assert (path.stat().st_size, sha(path)) == (index.loc[rel, "bytes"], index.loc[rel, "sha256"]), rel
            obtained.append(dict(path=rel, bytes=path.stat().st_size, sha256=sha(path)))
    pd.DataFrame(obtained).to_csv(out / "Input_Verification.csv", index=False)
    extracted = pd.read_csv(fixed / "calibration/SNA_values.csv")
    books = {}
    checked = []
    for r in extracted.itertuples(index=False):
        if r.file not in books:
            p = Path("sna", r.file)
            assert sha(p) == r.sha256, r.file
            books[r.file] = openpyxl.load_workbook(p, read_only=True, data_only=True)
        sheet = books[r.file][r.sheet]
        row = next(sheet.iter_rows(min_row=r.row, max_row=r.row, values_only=True))
        position = int(r.period[-4:]) - 2024
        numeric = [float(x) for x in row if isinstance(x, (int, float))]
        actual = numeric[len(numeric) - 1 + position]
        assert abs(actual-r.value_billion_yen) <= 0.05, (r, actual)
        checked.append({"file":r.file, "workbook_sheet":r.sheet, "row":r.row, "period":r.period,
                        "value_billion_yen":actual, "sha256":r.sha256})
    pd.DataFrame(checked).to_csv(out / "SNA_Workbook_Check.csv",index=False)
    cfc = extracted[extracted.item.str.contains("固定資本減耗") & extracted.period.eq("CY2024")].set_index("file").value_billion_yen / 1000
    gov = extracted[extracted.file.eq("Sector_Stocks.xlsx")].set_index("period").value_billion_yen / 1000
    split = [1139.6,527.6,730.1]
    rate = [0.10757,0.05900,0.03074]
    assert abs(sum(split)-2397.3)<1e-10
    calc = {
        "published_total_cfc_rate":cfc.sum()/((2316.6+2397.3)/2),
        "general_government_cfc_rate":cfc["2024c3_jp.xlsx"]/gov.loc[["end-CY2023","end-CY2024"]].mean(),
        "household_cfc_proxy":cfc["2024c4_jp.xlsx"]/((495.5+505.2)/2),
        "cal_weighted_rate":sum(x*y for x,y in zip(split,rate))/sum(split),
        "cal_residual_BN_at_target":(0.07348*sum(split)-split[1]*rate[1]-split[2]*rate[2])/split[0],
        "end_CY2024_GG_fixed_assets_trn":gov["end-CY2024"],
    }
    pd.Series(calc,name="value").to_csv(out/"Calibration_Arithmetic.csv")
    print(calc)
    annual=pd.read_csv(fixed/"results/i033_Expenditure_Annual.csv")
    parts=["market_consumption","imputed_rent","firm_investment","dwelling_investment","government_investment","npish_investment","other"]
    assert (annual.real_gdp-annual[parts].sum(axis=1)).abs().max()<5e-6
    sums=annual.groupby(["variant","case"])[parts+["real_gdp","depreciation","demand_bound"]].sum()
    relationships=[]
    for case in ("ZERO_SQ","ZERO_N3","M05_SQ","M05_N3"):
        for left,right in (("V2","V1"),("V2U","V2"),("V2R","V2")):
            relationships.append(dict(case=case,left=left,right=right,**(sums.loc[left,case]-sums.loc[right,case]).to_dict()))
    pd.DataFrame(relationships).to_csv(out/"i033_Independent_Aggregation.csv",index=False)
    firm=pd.read_csv(fixed/"results/i034_Firm_Investment_Annual.csv")
    assert (firm.investment-firm.ordinary_investment-firm.recon_delivered).abs().max()<2e-6
    assert (firm.investment-firm.renewal-firm.adjustment-firm.recon_order-firm.expansion_wanted+firm.undelivered).abs().max()<4e-6
    delta={}
    for (combo,case),g in firm.groupby(["combo","case"]):
        if all(list(x.year.sort_values())==list(range(2027,2056)) for _,x in g.groupby("condition")) and g.condition.nunique()==2:
            delta[combo,case]=g[g.condition.eq("complex")].investment.sum()-g[g.condition.eq("calm")].investment.sum()
    shapley=[]
    base_combos={f"{i:03b}" for i in range(8)}
    for case in sorted(set(firm.case)):
        effects={str(c):v for (c,k),v in delta.items() if k==case and str(c) in base_combos}
        if set(effects)!=base_combos:
            continue
        for i,name in enumerate(("NORMAL","DAMAGE","FIRM")):
            marginal=[]
            for order in itertools.permutations(range(3)):
                flags=["0"]*3
                for j in order:
                    before=effects["".join(flags)]
                    flags[j]="1"
                    if j==i:
                        marginal.append(effects["".join(flags)]-before)
                        break
            shapley.append(dict(case=case,switch=name,contribution=sum(marginal)/6))
    pd.DataFrame(shapley,columns=["case","switch","contribution"]).to_csv(out/"i034_Independent_Shapley.csv",index=False)
    print("Shapley rows",len(shapley),"combos",firm.combo.unique().tolist())
    stops=[]
    for p in (fixed/"logs").glob("*.log"):
        match=re.search(r"STOP unaccepted year (\d+):.*?'iteration': (\d+).*?'residual_vector': '([^']+)'",p.read_text())
        assert match,p
        year,iteration,vector=match.groups()
        stops.append(dict(tag=p.name.removesuffix("_Execution.log"),unaccepted_year=int(year),accepted_through=int(year)-1,
                          iteration=int(iteration),residual=max(map(abs,ast.literal_eval(vector)))))
    pd.DataFrame(stops).to_csv(out/"Diagnostic_Stops.csv",index=False)


if __name__ == "__main__":
    main()
