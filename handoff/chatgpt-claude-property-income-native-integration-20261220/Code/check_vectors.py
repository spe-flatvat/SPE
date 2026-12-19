"""Run Data/External_Income_Test_Vectors.json (tolerance 1e-9). Usage: python3 -I -B check_vectors.py <Data dir> <Work Data dir>"""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from ext_income import *; from ext_income_api import *
t = load_table(f"{sys.argv[2]}/External_Yields.csv"); bad = 0
for v in json.load(open(f"{sys.argv[1]}/External_Income_Test_Vectors.json")):
    s, c, nc, rec, at = external_property_income(v["state_in"], 2027, [], Params(**v["params"]), v["os_total"], v["profit_aftertax"], t)
    e = v["expect"]; ok = all(abs(a - b) < 1e-9 for x, y in zip(sorted(c), sorted(map(tuple, e["claims"]))) for a, b in zip(x[3:], y[3:])) and len(c) == len(e["claims"]) and all(abs(s[k] - e["state_out"][k]) < 1e-9 for k in ("equity_asset", "equity_liab"))
    print(v["id"], "PASS" if ok else "FAIL"); bad += not ok
sys.exit(bad)
