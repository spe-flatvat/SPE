"""Extract implementation evidence lines (file, line number, text) from fixed originals. Read-only; no model run.
Usage: python3 -I -B Extract_Evidence.py CACHE_ROOT TREE_6FFD OUT_LOG
CACHE_ROOT = folder holding <commit>/handoff/... checkouts (M21-3 style cache); TREE_6FFD = handoff folder of checkout 6ffd83bb...
Each entry: (label, root, path suffix, regex)."""
import re, sys, hashlib, glob
from pathlib import Path
cache, tree, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ITEMS = [
 ("macro: consumption target / partial adjustment / GDP=min / tax cap", tree, "chatgpt-n3-f-parity-implementation-20261122/Resolved_Macro_Source.py.txt",
  r"Ctarget=|C=\(1-p|I=\(1-p|desired=coreY|capacity=coreY|Y=min|pressure=p|tax=min|K=\(1-p|feedback=p|retained_used"),
 ("household cells MPC", cache, "chatgpt-c4-3-household-correction-20261209/Household.py", r"mpc_mode|active=|effective=|correction|Ctarget\+="),
 ("household settings", cache, "chatgpt-c4-3-household-correction-20261209/Settings.json", r"mpc_mode|alloc|vatnet"),
 ("capacity function / investment authorization", cache, "rp024-b10-3-price-nominal-real-dynamics-20261216/Growth.py", r"CAPITAL_ELASTICITY|DEPRECIATION|INITIAL_|\"capacity\"|RESERVE_SHARE|MAX_SLOWDOWN|authorized|preference|b10_technology_growth"),
 ("labor factor", cache, "rp024-b10-3-price-nominal-real-dynamics-20261216/Capacity.py", r"def labor_factor|lag_shortfall|labor_response|renewal_cap"),
 ("VAT investment link", cache, "chatgpt-f-vat-transmission-addon-20261210/VAT.py", r"vat_investment_share|fixed_residual|invest_nom"),
 ("F GFS mapping", cache, "chatgpt-f-common-fiscal-20261129/Policy.py", r"change\(\"(vat|cash_C|B_public|education|training|medical|pension)|UNASSIGNED"),
 ("N3 GFS mapping", cache, "chatgpt-n3-common-fiscal-20261129/Policy.py", r"\"(VAT|LABOUR_BUSINESS_TAX|FINANCIAL_TAX|DIVIDEND_TAX|CORPORATE_TAX|PUBLIC_PENSION|PENSION_DIVERSION|IN_KIND|MEDICAL_CLAIMS|HYPOTHETICAL_I)\""),
]
lines = []
for label, root, rel, pat in ITEMS:
    hits = glob.glob(str(root/"**"/rel), recursive=True)
    if not hits:
        lines.append(f"## {label}: NOT FOUND {rel}"); continue
    p = Path(hits[0]); data = p.read_bytes()
    lines.append(f"## {label}: {rel} sha256={hashlib.sha256(data).hexdigest()} bytes={len(data)}")
    for n, t in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
        if re.search(pat, t): lines.append(f"{n}: {t.strip()[:300]}")
out.write_text("\n".join(lines)+"\n", encoding="utf-8")
print(len(lines), "lines")
