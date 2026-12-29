"""Select fixed representative case settings and derive research comparisons."""
from pathlib import Path
import sys

source, destination = map(Path, sys.argv[1:])
jobs = []
for line in source.read_text().splitlines():
    fields = line.split()
    if not fields or not fields[0].startswith("ALL75_"):
        continue
    _, policy, *options = fields
    base = dict(option.split("=", 1) for option in options)
    for tag, end, gover, fx, recovery, depth in (
        ("JOIN75", 2075, True, "600", True, "5"),
        ("JOIN55", 2055, True, "600", True, "5"),
        ("GOV75", 2075, True, "", False, "5"),
        ("FX75", 2075, False, "600", False, "5"),
        ("REC75", 2075, False, "", True, "5"),
        ("BASE75", 2075, False, "", False, "5"),
        ("CLAUDE75", 2075, False, "UNLIMITED", True, "5"),
        ("FX300", 2075, True, "300", True, "5"),
        ("FX1200", 2075, True, "1200", True, "5"),
        ("GOVRATE", 2075, True, "600", True, "5"),
        ("REC0", 2075, True, "600", False, "5"),
        ("A15", 2055, True, "600", True, "15"),
    ):
        if tag in ("FX300", "FX1200") and policy != "N3":
            continue
        if tag in ("GOVRATE", "REC0", "A15") and policy != "SQ":
            continue
        env = dict(base, END=str(end), SPE_RESEARCH_END=str(end),
                   SPE_RESEARCH_GOV_DEMAND="ON" if gover else "",
                   SPE_RESEARCH_FX="0.63" if fx else "0",
                   SPE_RESEARCH_FX_INCOME="1.0" if fx else "0",
                   SPE_RESEARCH_ROW_FX_STOCK=fx if fx != "UNLIMITED" else "",
                   SPE_RESEARCH_WRITEOFF="3" if recovery else "0",
                   SPE_NFC_DIV="LINTNER" if recovery else "",
                   SPE_RESEARCH_ANDERSON=depth)
        if tag == "GOVRATE":
            env["SPE_RESEARCH_GOV_QUOTE"] = ".01047"
        jobs.append(" ".join([f"GFCR_{tag}_{policy}", policy, *
                             (f"{key}={value}" for key, value in env.items())]))
destination.write_text("\n".join(jobs) + "\n")
