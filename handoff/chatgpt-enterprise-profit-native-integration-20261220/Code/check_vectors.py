import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import profit_bridge as pb
V = json.load(open(sys.argv[1])); bad = 0
for v in V:
    o, _ = pb.step(v["input"], v["params"], pb.initial_state())
    for k, e in v["expected"].items():
        if abs(o[k] - e) > v["tolerance"]: bad += 1; print("FAIL", v["name"], k, e, o[k])
print(len(V), "vectors", bad, "mismatches")
