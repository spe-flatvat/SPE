#!/usr/bin/env python3
"""Build the M-26i job files from the fixed M-26h job lines.  Usage: jobs.py <m26h settings dir> <out dir>"""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
J = {}
for name in ("jobs_main.txt", "jobs_rep.txt", "jobs_shock.txt", "jobs_smoke.txt"):
    for line in (src / name).read_text().splitlines():
        t = line.split()
        if t:
            J[t[0]] = (t[1], dict(x.split("=", 1) for x in t[2:]))

CASES = [f"{e}_{g}_{p}" for e in ("DF", "DFC") for g in ("M05", "ZERO") for p in ("SQ", "F", "N3")]
REPS = ["DF_M05_SQ", "DF_M05_F", "DF_ZERO_N3"]


def derived(tag, drop=(), **put):
    policy, env = J[tag]
    env = {k: v for k, v in env.items() if k not in drop}
    env.update({k: str(v) for k, v in put.items() if v is not None})
    return policy, env


CK = {c: J["CK_" + c] for c in CASES if "CK_" + c in J}
CK["DF_M05_SQ"] = derived("CKVT_DF_M05_SQ", drop=("SPE_M26G_VATPROBE",))
CK["DF_ZERO_N3"] = derived("CKVT_DF_ZERO_N3", drop=("SPE_M26G_VATPROBE",))
CK["DF_M05_F"] = derived("CKB0_DF_M05_F", SPE_M26D_BACKLOG="0.8")
assert sorted(CK) == sorted(CASES)


def line(tag, base, drop=(), **put):
    policy, env = base
    env = {k: v for k, v in env.items() if k not in drop}
    env.update(put)
    return " ".join([tag, policy] + [f"{k}={v}" for k, v in env.items()])


W = dict(SPE_M26I_WEDGE_SUPPLY="1")
M = dict(W, SPE_M26I_REALUC="0.25")
smoke = [line("OFFR_DF_ZERO_N3", J["OFF_DF_ZERO_N3"]), line("OFFC_DF_M05_SQ", CK["DF_M05_SQ"]),
         line("M_DF_M05_SQ", CK["DF_M05_SQ"], **M), line("WVT_DF_M05_SQ", CK["DF_M05_SQ"], **W, SPE_M26G_VATPROBE="0.01")]
main = [line("M_" + c, CK[c], **M) for c in CASES if c != "DF_M05_SQ"]
SENS = {
    "W": (W, ()), "U50": (dict(W, SPE_M26I_REALUC="0.5"), ()), "U100": (dict(W, SPE_M26I_REALUC="1"), ()),
    "AF": (dict(M, SPE_M26I_ALLOC="INVEST_FIRST"), ()), "AFW": (dict(W, SPE_M26I_ALLOC="INVEST_FIRST"), ()),
    "SYMALL": (dict(M, SPE_STRUCT_ALLOC="SYMMETRIC_ALL"), ()), "GOV": (M, ("SPE_STRUCT_ALLOC",)),
    "REPL": (M, ("SPE_SHIFT",)), "SIG0": (dict(M, SPE_M25C_SIGMA="0"), ()),
    "K70": (dict(M, SPE_M26C_TARGET="0.7"), ()), "DES": (dict(M, SPE_M25C_EXPECT="DESIRED"), ()),
    "EXP": (dict(M, SPE_M26C_EXPECT="1"), ()),
}
sens = [line(f"{tag}_{c}", CK[c], drop=drop, **put) for tag, (put, drop) in SENS.items() for c in REPS]
SHOCK = dict(VT=dict(SPE_M26G_VATPROBE="0.01"), CS=dict(SPE_M26G_COSTPROBE="0.02"), WG=dict(SPE_M26G_WAGEPROBE="0.02"),
             DM=dict(SPE_REAL_INCOME_PROBE="5", SPE_M26C_PROBE_YEAR="2030", SPE_M26C_PROBE_PERSIST="1"),
             TF=dict(SPE_M26A_TFP="0.01"))
shock = [line(f"M{t}_{c}", CK[c], **M, **p) for c in ("DF_M05_SQ", "DF_ZERO_N3") for t, p in SHOCK.items()]
shock.append(line("WVT_DF_ZERO_N3", CK["DF_ZERO_N3"], **W, SPE_M26G_VATPROBE="0.01"))
out.mkdir(parents=True, exist_ok=True)
for name, rows in (("jobs_smoke.txt", smoke), ("jobs_main.txt", main), ("jobs_sens.txt", sens), ("jobs_shock.txt", shock)):
    (out / name).write_text("\n".join(rows) + "\n")
    print(name, len(rows))
