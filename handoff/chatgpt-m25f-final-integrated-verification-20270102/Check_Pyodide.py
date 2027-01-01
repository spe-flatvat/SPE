from pathlib import Path
import pandas as pd

native=Path("run/runs/X_DF_ZERO_SQ")
browser=Path("browser-output")
out=Path("delivery")
if (browser/"Volume_Measure_Annual.csv").exists() and (browser/"Kernel_ON_Annual.csv").exists():
    def read(path,name):
        return pd.read_csv(path/name).set_index("year").loc[2027:2055]
    bc=read(browser,"Kernel_ON_Annual.csv")
    nc=read(native,"Kernel_ON_Annual.csv")
    bv=read(browser,"Volume_Measure_Annual.csv")
    nv=read(native,"Volume_Measure_Annual.csv")
    assert bc.index.equals(nc.index) and len(bc)==29
    assert "M25H_owner_cost" in bc and bc.M25H_owner_cost.gt(0).all()
    table=pd.DataFrame(index=bc.index)
    for name,l,r in [("gdp_real",bv.real_gdp_constant_price,nv.real_gdp_constant_price),
                     ("owner_cost",bc.M25H_owner_cost,nc.M25H_owner_cost),
                     ("disposable_income",bc.HH_disposable,nc.HH_disposable),
                     ("market_consumption",bc.HH_market_consumption,nc.HH_market_consumption)]:
        table[name+"_browser"]=l
        table[name+"_native"]=r
        table[name+"_difference"]=l-r
    table.to_csv(out/"Pyodide_Annual_Comparison.csv")
    print(table.filter(like="_difference").abs().max().to_string())
else:
    print("No complete browser raw files at check time.")
