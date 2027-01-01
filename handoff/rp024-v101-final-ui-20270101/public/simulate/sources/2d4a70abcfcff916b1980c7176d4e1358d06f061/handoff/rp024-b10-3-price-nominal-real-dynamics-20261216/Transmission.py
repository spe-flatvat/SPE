"""Add real changes in the common social-security accounts to native demand."""
import json
import os


def inputs():
    return json.loads(os.environ.get("SPE_RISK_OPTIONS", "{}")).get("b4_inputs")


def terms(schedule, year, deflator):
    row = schedule["annual"][str(year)]
    household = row["household_real"] if schedule["mode"] != "OFF" else 0.
    employer = row["employer_real"] if schedule["mode"] in ("EMPLOYER", "ON") else 0.
    pension = row["pension_real"] if schedule["mode"] == "ON" else 0.
    services = row["care_real"] if schedule["mode"] == "ON" else 0.
    return ((pension-household)*deflator,
            -employer*schedule["employer_investment_response"]*deflator,
            services*schedule["care_domestic_response"]*deflator)


def one(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"B4 native hook is ambiguous or missing: {old}")
    return source.replace(old, new)


def instrument(source):
    """Apply once to SQ or F. Keep policy ledgers and distribution hooks intact."""
    if not inputs():
        return source
    source = one(source, "        feedback=p['income_feedback']*gap*coreD\n",
                 """        feedback=p['income_feedback']*gap*coreD
        from Transmission import inputs, terms
        b4_settings = inputs()
        if "b5" in b4_settings:
            from Income import channels
            b4_settings = dict(b4_settings, **b4_settings["b5"])
            b4_cash, b4_orders, b4_services, b5_state = channels(
                b4_settings, y, coreY, labor, labor_anchor, coreD, gap, p['income_feedback'])
        else:
            b4_cash, b4_orders, b4_services = terms(b4_settings, y, coreD)
            b5_state = None
        feedback += b4_cash
""")
    source = one(source, "        rows.append(r);prevN=N;prevY=Y",
                 "        if b5_state is not None: r['b5_income']=b5_state\n"
                 "        rows.append(r);prevN=N;prevY=Y")
    source = one(source, "p['lambda_I']*invest_nom/coreD",
                 "p['lambda_I']*(invest_nom+b4_orders)/coreD")
    source = one(source, "        desired=coreY",
                 "        w['service_production_nominal_delta_trn'] += b4_services\n"
                 "        desired=coreY")
    from Capacity import common
    source=common(source) if inputs().get("b6") else source
    if os.environ.get("SPE_B10_MODEL")=="ON":
        from Growth import common as growth
        source=growth(source)
    return source


def instrument_n3(source):
    """Apply once at N3's own cash and investment inputs, before fiscal solving."""
    source = one(source, " for y in range(2026,2056):",
                 " from Transmission import inputs, terms\n"
                 " b4_schedule = inputs()\n"
                 " for y in range(2026,2056):")
    source = one(source, "  feedback=par['income_feedback']*gap*d",
                 """  feedback=par['income_feedback']*gap*d
  if b4_schedule and "b5" in b4_schedule:
   from Income import channels
   b5_config=dict(b4_schedule, **b4_schedule["b5"])
   b4_cash,b4_orders,b4_services,b5_state=channels(
       b5_config,y,t['coreY'],t['labor'],self.base[2026]['labor'],d,gap,par['income_feedback'])
  else:
   b4_cash,b4_orders,b4_services=terms(b4_schedule,y,d) if b4_schedule else (0.,0.,0.)
   b5_state=None
  feedback += b4_cash
  w['service_production_nominal_delta_trn'] += b4_services""")
    source = one(source, "  annual.append(row)",
                 "  if b5_state is not None: row['b5_income']=b5_state\n  annual.append(row)")
    source = one(source, "(t['invest_nom']+investshift)/d",
               "(t['invest_nom']+investshift+b4_orders)/d")
    from Capacity import n3
    source=n3(source)
    if os.environ.get("SPE_B10_MODEL")=="ON":
        from Growth import n3 as growth
        source=growth(source)
    return source
