"""M-25a research switches (default OFF). Usage: apply_m25a.py STAGE_DIR  (STAGE_DIR = copy of official stages/bank_cb)
  SPE_M25A_HH_MORTGAGE=theta   share of household housing investment financed by a new, screened mortgage (0..1)
  SPE_M25A_HH_TERM=years       straight-line repayment term of the new household cohorts (used only with the switch above)
  SPE_M25A_NFC_CASH_TARGET=lam weight on "keep the opening deposit/GDP ratio" in the firm operating cash floor (0..1)
"""
import sys
from pathlib import Path

stage = Path(sys.argv[1])


def patch(name, old, new):
    p = stage / name
    s = p.read_text()
    assert s.count(old) == 1, (name, old, s.count(old))
    p.write_text(s.replace(old, new))


block = '''    # --- M-25a research switches (default OFF; src is unchanged when unset) ---
    m25_theta = float(os.getenv("SPE_M25A_HH_MORTGAGE", "0") or 0)
    m25_lam = float(os.getenv("SPE_M25A_NFC_CASH_TARGET", "0") or 0)
    if not (0 <= m25_theta <= 1 and 0 <= m25_lam <= 1):
        raise ValueError("M25A switch out of range")
    if m25_theta:
        src=exact_patch(src, "d.update(hh_trace, credit_request_hh=max(0.,hh_c_limit+i_hh_des-avail_h-old_room_h))",
            "d.update(hh_trace, credit_request_hh=max(0.,hh_c_limit+i_hh_des-avail_h-old_room_h)+M25_THETA*i_hh_des, M25A_mortgage_request=M25_THETA*i_hh_des)")
        src=exact_patch(src, """                new_draw = max(0., draw-legacy_room)
""", """                new_draw = max(0., draw-legacy_room)
                if sector == "HH":
                    m25_mort = min(max(0., iv["credit_approve_hh"]-new_draw), M25_THETA*i_hh_r)
                    new_draw += m25_mort
                    d["M25A_mortgage_draw"] = m25_mort
""")
        src=exact_patch(src, "        pay = L.pay; frac_dom = 1 - m\\n",
            "        pay = L.pay; frac_dom = 1 - m\\n        if active_credit: hh_borrow = hh_borrow + d[\\"M25A_mortgage_draw\\"]\\n")
    if m25_lam:
        src=exact_patch(src, 'floor_open = bp["floor_n"] * (P["NFC_dep_obs"] if "NFC_dep_obs" in P else 367.9669) / 600.0 * iv["funding_prior_nominal"]',
            'floor_open = bp["floor_n"] * (P["NFC_dep_obs"] if "NFC_dep_obs" in P else 367.9669) / 600.0 * iv["funding_prior_nominal"]\\n'
            '                m25_ratio = st.setdefault("m25a_nfc_ratio", max(0.,old[("NFC","DEP")][0]) / iv["funding_prior_nominal"])\\n'
            '                floor_open = (1.0-M25_LAM)*floor_open + M25_LAM*m25_ratio*iv["funding_prior_nominal"]\\n'
            '                d["M25A_nfc_cash_ratio"] = m25_ratio')
'''
anchor = '    if os.getenv("SPE_M25A_DUMP"): Path(os.environ["SPE_M25A_DUMP"]).write_text(src)\n'
p = stage / "AgentYear.py"
s = p.read_text()
plain = '    exec(compile(src,str(claude/"Code/behavior_run.py"),"exec"),ns)'
if anchor in s:
    s = s.replace(anchor, "")
assert s.count(plain) == 1
s = s.replace(plain, plain)
ns_at = '    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))\n'
assert s.count(ns_at) == 1
s = s.replace(ns_at, block + ns_at)
s = s.replace(plain, '    ns.update(M25_THETA=m25_theta, M25_LAM=m25_lam)\n' + plain)
p.write_text(s)

# Repayment term of the household cohorts (only when the mortgage switch is on).
patch("fin_credit.py", 'x[sector + "_funds"], int(p["maturity"]), p["loss_given_arrears"])',
      'x[sector + "_funds"], m25a_term(sector, p), p["loss_given_arrears"])')
s = (stage / "fin_credit.py").read_text()
s += '''

def m25a_term(sector, p):
    """M-25a: new household mortgages repay over SPE_M25A_HH_TERM years; unchanged when the switch is unset."""
    import os
    if sector == "hh" and float(os.getenv("SPE_M25A_HH_MORTGAGE", "0") or 0):
        return int(os.getenv("SPE_M25A_HH_TERM", "25"))
    return int(p["maturity"])
'''
(stage / "fin_credit.py").write_text(s)
patch("AgentYear.py", 'term=credit_session.p.get("maturity", credit_defaults["maturity"]))',
      'term=__import__("fin_credit").m25a_term("hh", {"maturity": credit_session.p.get("maturity", credit_defaults["maturity"])}))')
patch("AgentYear.py", 'origin=cohort["year"], maturity_year=cohort["year"]+5,',
      'origin=cohort["year"], maturity_year=cohort["year"]+__import__("fin_credit").m25a_term(sector, credit_session.p if "maturity" in credit_session.p else {"maturity":5}),')
print("applied")
