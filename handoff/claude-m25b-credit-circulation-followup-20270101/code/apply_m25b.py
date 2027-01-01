"""Apply the M-25b research switches to a COPY of the formal Stage/bank_cb.  usage: apply_m25b.py <bank_cb dir>
Every edit must match exactly once.  With all switches unset the formal path is unchanged."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError(("expected exactly one match", text.count(old), old[:80]))
    return text.replace(old, new)


agent = (stage / "AgentYear.py").read_text()

# 1. trial: group plan and legacy repayment (inside the generated source of the corporate funding route)
agent = edit(agent, "                funds = corporate_plan(**funding_inputs)\n",
"""                import M25B
                if M25B.active() and not M25B.split():
                    funding_inputs["commitments"] += M25B.CUR["legacy_paid"]
                funds = corporate_plan(**funding_inputs)
""")
agent = edit(agent, '                d["CFP_legacy_floor_at_trial_gdp"] = floor_n\n',
"""                d["CFP_legacy_floor_at_trial_gdp"] = floor_n
                if M25B.active():
                    if M25B.split():
                        m25 = M25B.trial(funding_inputs, max(0.,iv["credit_repay_nfc"]),
                                         max(0.,iv["credit_approve_nfc"])*DIAG_BANK)
                        avail_n = m25["own"]; room_n = m25["used"]; fund_n = m25["budget"]
                        d.update(m25["detail"]); d["credit_request_nfc"] = m25["bank_demand"]
                    L.repay_loan("NFC", M25B.CUR["legacy_paid"])
""")

# 2. year opening: predetermined maturity, rollover, group caps
anchor = "            if wc_expect and corporate_funding_rows:\n"
agent = edit(agent, anchor,
"""            import M25B
            if M25B.active():
                if credit_session is None or not corporate_funding_active:
                    raise ValueError("M25B needs the native credit and corporate funding routes")
                from credit_engine import cohort_step as m25_step, cohort_new as m25_new
                from fin_credit import P0 as m25_p0
                m25_pars = {**m25_p0, **credit_session.p}
                m25_due, _ = m25_step(credit_session.s.get("cohorts_nfc", m25_new()), year, 0., 0.,
                                      int(m25_pars["maturity"]), m25_pars["loss_given_arrears"])
                m25_gdp = float(state.rows[-1]["gdp_nominal"])
                M25B.open_year(year, credit_session, float(state.led.A["NFC"]["DEP"]), float(state.led.L["NFC"]["LOAN"]),
                               corporate_funding_rows, m25_gdp, 0.3 * 367.9669 / 600.0 * m25_gdp, m25_due["due_total"], state.Kc)
""" + anchor)

# 3. accepted year: update group balances
anchor = '                credit_rows.append(dict(credit_result,status="COMMITTED"))\n'
agent = edit(agent, anchor, anchor +
"""                import M25B
                if M25B.active():
                    M25B.commit(year, row, approved, float(trial.led.A["NFC"]["DEP"]), float(trial.led.L["NFC"]["LOAN"]), trial.led.flows, credit_session, float(dividend_trace["div_declared"]) if dividend_trace is not None and "div_declared" in dividend_trace else 0.)
""")
# 4. dividend covenant: optional netting of refinanced instalments (switch default OFF)
agent = edit(agent, """                        cap_cov = max(0., float(corporate_funding_rows[-1]["operating_cash"])
                                      - float(credit_rows[-1].get("scheduled_nfc", 0.)))
""", """                        cap_cov = __import__("M25B").covenant_cap(float(corporate_funding_rows[-1]["operating_cash"]),
                                      float(credit_rows[-1].get("scheduled_nfc", 0.)))
""")
# 5. solver iteration budget (switch default unset; tolerances untouched)
agent = edit(agent, "            for i in range(1,1801 if hh_trial_restart else 401):\n",
             "            for i in range(1, __import__(\"M25B\").iteration_limit(1801 if hh_trial_restart else 401)):\n")
(stage / "AgentYear.py").write_text(agent)

native = (stage / "NativeCredit.py").read_text()
native = edit(native, "    screen, _ = step(dict(x, **choice), session.p, base)\n",
"""    if __import__("M25B").new_mode():
        x["m25b_group_funds"] = {g: row["M25B_%s_repay_funds" % g] for g in ("D", "S")}
    m25b_cap = None   # M-25b: when a group cannot cover its own instalments, the rest stays overdue
    if row.get("M25B_repay_shortfall", 0.) > 1e-9:
        m25b_cap = max(0., row["M25B_repay_funds"])
        x["nfc_funds"] = min(x["nfc_funds"], m25b_cap)
    screen, _ = step(dict(x, **choice), session.p, base)
""")
native = edit(native, "    result = dict(year=year, **outcome)\n",
"""    result = dict(year=year, **outcome)
    if m25b_cap is not None:
        result["m25b_funds_cap"] = m25b_cap
""")
(stage / "NativeCredit.py").write_text(native)

audit = (stage / "Intraperiod.py").read_text()
audit = edit(audit, "            if not isclose(reconstructed,r[\"repayment_funds_nfc\"],rel_tol=0.,abs_tol=TOL):\n",
"""            if "m25b_funds_cap" in r:   # M-25b: same exact identity, with the group's own-money limit
                reconstructed = min(reconstructed, r["m25b_funds_cap"])
            if not isclose(reconstructed,r["repayment_funds_nfc"],rel_tol=0.,abs_tol=TOL):
""")
(stage / "Intraperiod.py").write_text(audit)

credit = (stage / "fin_credit.py").read_text()
credit = edit(credit, '        provision = p["loss_given_arrears"] * new_arrears\n',
'        provision = p["loss_given_arrears"] * (new_arrears + s.get("m25b_new_arrears", 0.))   # M-25b legacy arrears (0 when OFF)\n')
credit = edit(credit, 'x[sector + "_funds"], int(p["maturity"]), p["loss_given_arrears"])\n',
              'x[sector + "_funds"], int(p["maturity"]), p["loss_given_arrears"],\n'
              '                group_funds=x.get("m25b_group_funds") if sector == "nfc" else None)\n')
(stage / "fin_credit.py").write_text(credit)

engine = (stage / "credit_engine.py").read_text()
engine = edit(engine, "def cohort_step(state, year, draw, funds, term=5, lgd=0.5):\n",
              "def cohort_step(state, year, draw, funds, term=5, lgd=0.5, group_funds=None):\n")
engine = edit(engine, """        k = year - c["year"]
        inst = c["principal"] / term if 1 <= k <= term else 0.0
""", """        k = year - c.get("vintage", c["year"])                      # M-25b follow-up: owner-tagged contracts
        n = c.get("term", term)
        inst = c["principal"] / n if 1 <= k <= n and not c.get("flat") else 0.0
        if c.get("adj"):                                            # term extension: moves instalments, forgives nothing
            inst += c["adj"].get(year, 0.0)
""")
# the pooled rule stays byte for byte; group payment is a separate branch used only when group_funds is given
engine = edit(engine, """    total_due_unpaid = sum(max(0.0, c["due_cum"] - c["paid"]) for c in st["cohorts"])
    paid = min(total_due_unpaid, funds); rem = paid
    ordered = sorted(st["cohorts"], key=lambda c: c["year"])
    for prior_only in (True,False):
""", """    total_due_unpaid = sum(max(0.0, c["due_cum"] - c["paid"]) for c in st["cohorts"])
    paid = min(total_due_unpaid, funds); rem = paid
    ordered = sorted(st["cohorts"], key=lambda c: c["year"])
    if group_funds:   # each group serves its own contracts from its own money (scaled if the engine limit is lower)
        total = sum(group_funds.values())
        scale = min(1.0, max(0.0, funds) / total) if total > 0 else 0.0
        paid = 0.0
        for g, value in sorted(group_funds.items()):
            rem = value * scale
            for prior_only in (True,False):
                for c in ordered:
                    if c.get("g", "D") == g:
                        owe = past_due[c["year"]] if prior_only else max(0.0,c["due_cum"]-c["paid"])
                        applied = min(owe, rem)
                        c["paid"] += applied
                        rem -= applied
                        paid += applied
        ordered = []
    for prior_only in (True,False):
""")
(stage / "credit_engine.py").write_text(engine)
shutil.copy(Path(__file__).resolve().parent / "M25B.py", stage / "M25B.py")
print("applied")
