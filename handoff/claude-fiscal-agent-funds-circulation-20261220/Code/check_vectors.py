"""Run Data/Test_Vectors.json through fce_api.settle_year and compare with expected values (tolerance 1e-9).
Usage: python3 -I -B check_vectors.py <Data dir>"""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from fce_api import settle_year
bad = 0
for t in json.load(open(f"{sys.argv[1]}/Test_Vectors.json")):
    st = dict(t["state"]); st.setdefault("reserve", {})
    new, res = settle_year(st, t.get("year", 1), t["claims"], t["financing"], t["opts"])
    a, ok = res["annual"], True
    for k, v in t["expect"].items():
        if k == "dep": ok &= all(abs(new["dep"].get(s, 0) - x) < 1e-9 for s, x in v.items())
        elif k == "ext": ok &= abs(new["ext"] - v) < 1e-9
        else: ok &= abs(a[k] - v) < 1e-9
    print(t["id"], "PASS" if ok else "FAIL"); bad += (not ok)
sys.exit(1 if bad else 0)
