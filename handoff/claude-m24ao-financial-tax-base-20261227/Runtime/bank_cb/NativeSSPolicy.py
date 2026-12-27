"""M24t: pension indexation (current law), N3 pension start age, F income-linked premium relief.  All default OFF, none adopted.

SPE_SS_PENSION_BASE=COHORT        current-law indexation base: new awards follow wages, existing awards follow the lower
                                  of prices and wages.  The fixed model indexes the whole stock to prices.
SPE_SS_PENSION_SLIDE=LAW2025_B2052 | LAW2025_B2034
                                  macro-economic slide.  Earnings-related part to FY2030 at one third (2025 Act);
                                  basic part to FY2052 / FY2034 (official projections, scenario assumption).
SPE_N3_PENSION_AGE=75_2038 | 75_SLOW   (N3 only, diagnostic) start age by the year a cohort turns 65.
SPE_F_PREMIUM_RELIEF=T30 | T40 | FLAT40  (F only, from 2028, diagnostic) household own-share relief.
SPE_F_PREMIUM_FUND=STATE | FUNDS  who bears the relief.
"""
import os

START, F_START = 2027, 2028
BASIC_SHARE = 24.7 / 54.1          # basic-pension benefits / all public-pension benefits, FY2023 (MHLW financial report)
TURNOVER = 1.0 / 22.0              # assumption: about 22 years of receipt after 65
LIFE = 0.003                       # statutory life-expectancy term of the slide
TREASURY_BASIC = 0.5               # national treasury bears half of basic-pension benefits
PRE_CPI = 0.02                     # assumption for the year before the run (fiscal source FY2026 price assumption)
# NTA private-sector wage survey 2024: total wages by wage class (100 million yen), classes up to 5 million yen; all classes
CLASSES = ((0.5, 31542), (1.5, 81360), (2.5, 170626), (3.5, 290534), (4.5, 353073))
ALL_WAGES = 2452894
FLAT_SHARE = sum(w for _, w in CLASSES) / ALL_WAGES
# linear taper from the maximum at zero income to nothing at 5 million yen (class midpoints)
TAPER_SHARE = sum(w * (1.0 - m / 5.0) for m, w in CLASSES) / ALL_WAGES
RELIEF = dict(T30=0.30 * TAPER_SHARE, T40=0.40 * TAPER_SHARE, FLAT40=0.40 * FLAT_SHARE)
SLIDE_END = dict(LAW2025_B2052=2052, LAW2025_B2034=2034)
AGE = ("75_2038", "75_SLOW")


def _get(name, allowed):
    v = os.getenv(name, "")
    if v and v not in allowed:
        raise ValueError(f"{name} must be one of {tuple(allowed)} or unset")
    return v


def settings():
    s = dict(base=_get("SPE_SS_PENSION_BASE", ("COHORT",)), slide=_get("SPE_SS_PENSION_SLIDE", SLIDE_END),
             age=_get("SPE_N3_PENSION_AGE", AGE), relief=_get("SPE_F_PREMIUM_RELIEF", RELIEF),
             fund=_get("SPE_F_PREMIUM_FUND", ("STATE", "FUNDS")))
    policy = os.getenv("SPE_NATIVE_TAX_POLICY", "")
    if s["age"] and policy != "N3":
        raise ValueError("SPE_N3_PENSION_AGE applies to the N3 route only")
    if s["relief"] and policy != "F":
        raise ValueError("SPE_F_PREMIUM_RELIEF applies to the F route only")
    if bool(s["relief"]) != bool(s["fund"]):
        raise ValueError("set SPE_F_PREMIUM_RELIEF and SPE_F_PREMIUM_FUND together")
    if any(s.values()) and not (os.getenv("SPE_SS_LEDGER_BASIS") == "SNA_SS" and os.getenv("SPE_SS_TRANSFER_BASIS") == "OWN"):
        raise ValueError("M24t switches need the M24s ledger composition and transfer switches")
    return s


def enabled():
    return any(settings().values())


def start_age(year_turning_65, mode):
    y = year_turning_65
    if y < 2033:
        return 65.0
    step = 10.0 / 6.0 if mode == "75_2038" else 1.0
    return min(75.0, 65.0 + step * (y - 2032))


def recipient_ratio(year, mode, age65plus, age75plus):
    """Recipients / persons 65+.  Persons 65-74 are spread evenly over single ages (assumption)."""
    not_paid = sum(1.0 - min(1.0, max(0.0, a + 1 - start_age(year - (a - 65), mode))) for a in range(65, 75)) / 10.0
    return 1.0 - (age65plus - age75plus) / age65plus * not_paid


def indexation(year, history, labor, s):
    """Factors for `year` from years already committed only (predetermined).  history: {year: (prices, wage)}."""
    def cpi(t):                                  # price change of year t
        return history[t][0] / history[t - 1][0] - 1.0 if t - 1 in history and t in history else PRE_CPI
    def real_wage(t):
        if t - 1 not in history or t not in history:
            return 0.0
        return (history[t][1] / history[t - 1][1]) / (history[t][0] / history[t - 1][0]) - 1.0
    def insured(t):                              # proxy: model employment, change into year t
        t = min(max(t, START), max(labor.index))
        return float(labor.loc[t]) / float(labor.loc[t - 1]) - 1.0
    new = stock = base = 1.0
    k = dict(basic=1.0, prop=1.0)
    carry = dict(basic=0.0, prop=0.0)
    last = dict(rate=0.0, real_wage=0.0)
    end = dict(basic=SLIDE_END.get(s["slide"], 0), prop=2030 if s["slide"] else 0)
    for t in range(START, year + 1):
        p = cpi(t - 1)
        rw = sum(real_wage(u) for u in (t - 4, t - 3, t - 2)) / 3.0
        g_new = (1.0 + p) * (1.0 + rw) - 1.0
        g_old = min(p, g_new)
        new *= 1.0 + g_new
        stock = (1.0 - TURNOVER) * stock * (1.0 + g_old) + TURNOVER * new
        base *= 1.0 + p
        d = sum(insured(u) for u in (t - 4, t - 3, t - 2)) / 3.0
        rate = max(0.0, 1.0 - (1.0 + d) * (1.0 - LIFE))
        g = g_old if s["base"] else p
        for part in ("basic", "prop"):
            if t > end[part]:
                continue
            due = rate / (3.0 if part == "prop" else 1.0) + carry[part]
            used = min(due, max(0.0, g))         # the slide never cuts the nominal amount; the rest is carried over
            carry[part] = due - used
            k[part] *= 1.0 - used
        last = dict(rate=rate, real_wage=rw)
    return dict(base=stock / base if s["base"] else 1.0, basic=k["basic"], prop=k["prop"], slide_rate=last["rate"], real_wage_3y=last["real_wage"])


def apply(rules, year, history, demo, hh_ratio, shares, skip_relief=False):
    """Change the year's fiscal rows in place; return the record of what was changed."""
    s = settings()
    ss, central = rules["SOCIAL_SECURITY"], rules["CENTRAL"]
    row = dict(year=year, pension_base_factor=1.0, slide_factor_basic=1.0, slide_factor_prop=1.0, slide_rate=0.0, real_wage_3y=0.0,
               recipient_ratio=1.0, pension_before=ss["pension"], pension_after=ss["pension"], basic_subsidy_change=0.0,
               relief_rate=0.0, relief=0.0)
    targeted = dict.fromkeys(("PEN", "MED", "LTC", "OTH"), 0.0)
    if s["base"] or s["slide"] or s["age"]:
        f = indexation(year, history, demo["L_used"], s)
        h = recipient_ratio(year, s["age"], float(demo.loc[year, "elderly"]), float(demo.loc[year, "age75"])) if s["age"] else 1.0
        before = ss["pension"]
        basic = before * BASIC_SHARE * f["base"] * f["basic"] * h
        prop = before * (1.0 - BASIC_SHARE) * f["base"] * f["prop"] * h
        change = TREASURY_BASIC * (basic - before * BASIC_SHARE)     # public share moves with the basic pension
        ss["pension"] = basic + prop
        targeted["PEN"] += change
        ss["transfer_in"] += change
        central["transfer_out"] += change
        row.update(pension_base_factor=f["base"], slide_factor_basic=f["basic"], slide_factor_prop=f["prop"], slide_rate=f["slide_rate"],
                   real_wage_3y=f["real_wage_3y"], recipient_ratio=h, pension_after=ss["pension"], basic_subsidy_change=change)
    if s["relief"] and year >= F_START and not skip_relief:   # M24u computes the relief itself
        total = sum(v["social_contributions"] for v in rules.values())
        relief = RELIEF[s["relief"]] * total * hh_ratio
        ss["social_contributions"] -= relief
        if s["fund"] == "STATE":   # compensation follows the schemes whose contributions fall
            for scheme in targeted:
                targeted[scheme] += relief * float(shares.loc[scheme, "contrib_share"])
            ss["transfer_in"] += relief
            central["transfer_out"] += relief
        row.update(relief_rate=RELIEF[s["relief"]], relief=relief)
    row.update({"targeted_" + k: v for k, v in targeted.items()})
    return row
