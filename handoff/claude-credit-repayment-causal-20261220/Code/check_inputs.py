"""Verify the bytes used equal the fixed Git blobs. usage: check_inputs.py <extracted_root> <git_repo> -> Data/Input_Sources.csv"""
import sys, hashlib, subprocess, csv
from pathlib import Path
root = Path(sys.argv[1]); repo = sys.argv[2]; out = Path(sys.argv[3])
COMMIT = "a320bbb394858f738b69968c6d28e82e601bfc77"
BASE = "handoff/chatgpt-financial-agent-native-integration-20261220/"
files = ["Integration/Report.md", "Integration/Interface.md", "Integration/Code/fin_credit.py", "Integration/Code/NativeCredit.py",
         "Integration/Code/AgentYear.patch", "Integration/Code/CashBridge.patch", "Integration/Code/Test_Integration.py",
         "Integration/Results/Annual.csv", "Integration/Results/Integrated_Checks.csv", "Integration/Results/Cumulative_2027_2055.csv",
         "Results/enterprise_profit.csv", "Results/ledger.csv", "Results/Balance_Sheets.csv", "Code/Check_Credit_Contract.py"]
for case in ("STANDARD", "CAPITAL", "LIQUIDITY", "FUND"):
    files += ["Integration/Results/%s/%s" % (case, f) for f in ("Credit_Annual.csv", "repayments.csv", "unpaid_lines.csv", "ledger.csv")]
rows = []; bad = 0
for f in sorted(files):
    data = (root / f).read_bytes()
    blob = subprocess.run(["/usr/bin/git", "-C", repo, "show", "%s:%s%s" % (COMMIT, BASE, f)], capture_output=True, check=True).stdout
    ok = data == blob; bad += (not ok)
    rows.append([COMMIT, BASE + f, len(data), hashlib.sha256(data).hexdigest(), "IDENTICAL_TO_GIT_BLOB" if ok else "MISMATCH"])
with open(out, "w", newline="") as h:
    w = csv.writer(h); w.writerow(["source_commit", "path", "bytes", "sha256", "status"]); w.writerows(rows)
print("inputs", len(rows), "mismatch", bad)
sys.exit(1 if bad else 0)
