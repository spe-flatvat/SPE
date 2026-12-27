"""Build Config/Jobs.txt (M24ar final matrix) from the fixed M24aq and M24ap job files.  No model run.
usage (in the delivery directory): python -I -B Code/jobs_ar.py"""
from pathlib import Path


def read(p):
    return {l.split()[0]: l.split()[1:] for l in open(p, encoding="utf-8") if l.strip()}


Q = read("../claude-m24aq-cumulative-integration-20261227/Config/Jobs.txt")
P_ = read("../claude-m24ap-social-insurance-comparison-20261227/Config/Jobs.txt")
POL = ("SQ", "F", "N3")


def kv(line):
    return dict(x.split("=", 1) for x in line[1:])


def final(env, copay="N50"):
    env = dict(env)
    if env.get("SPE_SS_COPAY") == "N55":
        env["SPE_SS_COPAY"] = copay
    env["SPE_WEDGE_SOLVER"] = "ENDPOINT"
    return env


def diff(a, b):
    """switches that turn environment a into environment b"""
    return {k: b.get(k) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}


def apply(env, d):
    env = dict(env)
    for k, v in d.items():
        env.pop(k, None) if v is None else env.__setitem__(k, v)
    return env


jobs = {}


def add(tag, pol, env):
    assert tag not in jobs, tag
    jobs[tag] = [pol] + [f"{k}={v}" for k, v in env.items()]


def base(g, c, p):
    """candidate P environment (M24aq), growth 0% of a crisis case taken from the 0% - 0.5% difference of the calm case"""
    env = kv(Q[f"GM_{c}_P_{p}"])
    if g == "G0":
        env = apply(env, diff(kv(Q[f"GM_PZ_P_{p}"]), kv(Q[f"G0_PZ_P_{p}"])))
    return env


# 1. mainline: 24 runs
for g in ("GM", "G0"):
    for c in ("PZ", "CP", "TW", "NA"):
        for p in POL:
            add(f"{g}_{c}_P_{p}", p, final(base(g, c, p)))
# 2. regression with every new switch off (M24ap mainline M, unchanged lines)
for p in POL:
    jobs[f"GM_PZ_M_{p}"] = P_[f"GM_PZ_M_{p}"]
# 3. social-insurance readings S0-S5 under P (the difference M24ap S - M applied to P)
for g, c, ss in (("GM", "PZ", ("S0", "S1", "S2", "S3", "S4", "S5")), ("GM", "CP", ("S0", "S3", "S4", "S5")),
                 ("G0", "PZ", ("S0", "S3", "S5"))):
    for s in ss:
        for p in POL:
            d = diff(kv(P_[f"GM_PZ_M_{p}"]), kv(P_[f"GM_PZ_{s}_{p}"]))
            add(f"{g}_{c}_P{s}_{p}", p, final(apply(base(g, c, p), d)))
# 4. settlement-order reading V2, N3 corporate-rate readings
for t in ("GM_PZ_PV2_SQ", "GM_PZ_PV2_F", "GM_PZ_PV2_N3", "GM_CP_PV2_N3"):
    add(t, t.split("_")[-1], final(kv(Q[t])))
for g in ("GM", "G0"):
    for code in ("PD20", "PSTAT", "PNAT"):
        add(f"{g}_PZ_{code}_N3", "N3", final(kv(Q[f"{g}_PZ_{code}_N3"])))
# 5. N3 co-payment lower side (today's ceilings), F budget-stage securing
for g, c in (("GM", "PZ"), ("G0", "PZ"), ("GM", "CP")):
    add(f"{g}_{c}_PC50_N3", "N3", final(base(g, c, "N3"), copay="N50CAP"))
for c in ("PZ", "CP"):
    d = diff(kv(P_["GM_PZ_M_F"]), kv(P_["GM_PZ_FACC_F"]))
    add(f"GM_{c}_PFA_F", "F", final(apply(base("GM", c, "F"), d)))

text = "".join(f"{t} {' '.join(v)}\n" for t, v in jobs.items())
stored = Path("Config/Jobs.txt")


def meaning(s):
    return [(x.split()[0], x.split()[1], sorted(x.split()[2:])) for x in s.splitlines() if x.strip()]


# The stored table is the one that was run.  It is kept when the content is the same; only the order of the switches
# within a line may differ.
if stored.exists() and meaning(stored.read_text(encoding="utf-8")) == meaning(text):
    print("Config/Jobs.txt: same tags, order and switches as the stored table (kept)")
else:
    assert not stored.exists(), "differs from the stored table; remove it to write a new one"
    stored.write_text(text, encoding="utf-8")
print(len(jobs), "jobs")
for t in ("G0_CP_P_N3", "GM_CP_PS4_F", "GM_PZ_PS5_N3", "GM_PZ_PFA_F"):
    print(t, "diff from GM_PZ_P:", diff(kv(Q["GM_PZ_P_" + t.split("_")[-1]]), dict(x.split("=", 1) for x in jobs[t][1:])))
print("G0-GM:", diff(kv(Q["GM_PZ_P_N3"]), kv(Q["G0_PZ_P_N3"])))
print("PS4_F equals M24aq line apart from solver:", diff(kv(Q["GM_CP_PS4_F"]), dict(x.split("=", 1) for x in jobs["GM_CP_PS4_F"][1:])))
