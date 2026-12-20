import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import fin_credit as fc
V = json.load(open(sys.argv[1])); bad = 0
for v in V:
    o, _ = fc.step(v["input"], v["params"], v["state"])
    for k, e in v["expected"].items():
        if abs(o[k] - e) > 1e-9: bad += 1; print("FAIL", v["name"], k, e, o[k])
    if o["binding"] != v["binding"]: bad += 1; print("FAIL binding", v["name"], v["binding"], o["binding"])
print(len(V), "vectors", bad, "mismatches")
