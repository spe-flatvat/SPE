"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
WB = "handoff/chatgpt-performance-accrual-policy-comparison-20261220/"
FIXED = {"w9f8": ("9f8fc7fefc258e79d6c65655498ced1e7eadf495", WB),
         "p2d16": ("2d168a8bc17e6879d3fa1614e0159568514729c6", "policies/"),
         "s6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted/"),
         "b2812": ("2812582f56f0e9e2cf564cf3c00732934c14c6db", "handoff/rp024-policy-connection-completion-20261214/"),
         "req": ("c21aff207d9978733fa78d44b2dd83b0ad032ae5", "handoff/claude-common-tax-policy-integration-request-20261221/"),
         "c9c58": ("9c587c8e9b64ace6c312cbe813858dfff112bb8e", "handoff/claude-performance-accrual-closure-20261220/")}
USED = [("req", "Request.md", "fixed request"),
        ("w9f8", "Report.md", "latest Work report"), ("w9f8", "Policy_Connection.md", "Work judgement of F/N3 connection gaps"),
        ("w9f8", "Code/AgentYear.patch", "trial wiring incl. tax_sources calls"), ("w9f8", "Code/NativeTrade.patch", "TAX_SOURCES basis table, tax_sources()"),
        ("w9f8", "Code/fulfilment.py", "Work copy of the fulfilment pure functions"),
        ("w9f8", "Results/SQ/Kernel_ON_Annual.csv", "SQ annual state (HH consumption, defl, profits)"),
        ("w9f8", "Results/SQ/Tax_Sources.csv", "SQ tax sources accrued/cash/unpaid by payer->payee"),
        ("w9f8", "Results/SQ/Tax_Source_Coverage.csv", "Work coverage summary of tax sources"),
        ("w9f8", "Results/SQ/Fiscal_Source_Components.csv", "SQ government revenue components by scope"),
        ("w9f8", "Results/SQ/Trade_Invoices.csv", "invoice-level order/cash/credit/undelivered/delivered"),
        ("w9f8", "Results/SQ/Fulfilment_By_Sector.csv", "sector-level fulfilment"), ("w9f8", "Results/SQ/SQ_Checks.csv", "Work SQ checks"),
        ("w9f8", "Results/S1_Transmission.csv", "Work S1 interventions"),
        ("p2d16", "FreedomPolicies.md", "formal F text"), ("p2d16", "New3linesPolicies.md", "formal N3 text"), ("p2d16", "StatusQuo.md", "formal SQ text"),
        ("s6d68", "2024i4_jp.csv", "SNA FY2024 general government account (tax items)"), ("s6d68", "2024s6_jp.csv", "SNA FY2024 sector tax receipts"),
        ("b2812", "Run.py", "existing B1 N3 pre-hike decision (n3_decision)"), ("b2812", "Settings.json", "existing B1 thresholds"), ("b2812", "Connection_Status.md", "existing policy connection status"),
        ("c9c58", "Code/fulfilment.py", "prior Claude fulfilment functions (reused byte-identical)"), ("c9c58", "Code/trade_credit.py", "prior Claude trade-credit functions")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
