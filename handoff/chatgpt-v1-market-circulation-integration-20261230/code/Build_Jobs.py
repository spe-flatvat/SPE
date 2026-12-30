"""Derive the experiments from the fixed Claude representative job file."""
from pathlib import Path
import sys

source = Path(sys.argv[1])
dest = Path(sys.argv[2])
liquidity = "SPE_RESEARCH_HQLA_REALIZABLE=.50"
fx = "SPE_RESEARCH_FX_ASSET_RATE=.01 SPE_RESEARCH_FX_ASSET_TENOR=15"
for tag, options, end in [
    ("JOIN", f"{liquidity} {fx}", 2075),
    ("JOIN30", f"{liquidity} {fx}", 2055),
    ("LIQ", liquidity, 2075),
    ("FX", fx, 2075),
]:
    jobs = []
    for line in source.read_text().splitlines():
        job, *tokens = line.split()
        tokens = [
            f"{token.split('=')[0]}={end}"
            if token.startswith(("END=", "SPE_RESEARCH_END="))
            else token
            for token in tokens
        ]
        jobs.append(" ".join([job.replace("ALLC_", f"MC_{tag}_", 1), *tokens, options]))
    (dest / f"{tag}.txt").write_text("\n".join(jobs) + "\n")
