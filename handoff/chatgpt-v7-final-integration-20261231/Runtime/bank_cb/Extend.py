"""Research only (default OFF): extend the exogenous schedules beyond FY2055 for boundary sensitivity.

SPE_RESEARCH_END   last year (2056-2075). Unset or 2055: nothing is changed.
SPE_RESEARCH_DEMOG TREND (default): each demography column and age/sex/nationality cell keeps its 2045-2055 average annual log change.
                   HOLD: 2055 values are kept.
Years up to 2055 are never modified. This is not a forecast: it only continues the existing schedules by the stated rules.
"""
import math
import os
from copy import deepcopy

BASE_END = 2055
END = int(os.getenv("SPE_RESEARCH_END", "") or BASE_END)
if not BASE_END <= END <= 2075:
    raise ValueError("SPE_RESEARCH_END must be 2055-2075")
DEMOG = os.getenv("SPE_RESEARCH_DEMOG", "") or "TREND"
if DEMOG not in ("TREND", "HOLD"):
    raise ValueError("SPE_RESEARCH_DEMOG must be TREND or HOLD")
EXTRA = range(BASE_END + 1, END + 1)
TREND_FROM = 2045
RENEWAL_CYCLE = 6


def _growth(a, b, years):
    return (b / a) ** (1. / years) - 1. if a > 0 and b > 0 else 0.


def options(opts):
    """Extend the 30-year route options (index 0 = 2026) to END."""
    if END == BASE_END:
        return opts
    o = deepcopy(dict(opts))
    n = len(EXTRA)
    assert len(o["capital"]) == 30
    for key in ("combined", "tw", "na", "inflation"):        # event schedules: no new events after 2055
        assert abs(o[key][-1]) < 1e-12, (key, o[key][-1])
        o[key] = list(o[key]) + [0.] * n
    for key in ("multipliers", "m24ai_event_multiplier"):
        if key in o:
            o[key] = list(o[key]) + [1.] * n
    g = _growth(o["prices"][-11], o["prices"][-1], 10)       # domestic price path keeps its last 10-year average growth
    o["prices"] = list(o["prices"]) + [o["prices"][-1] * (1. + g) ** (i + 1) for i in range(n)]
    residual = o["household"]["fixed_residual"]
    o["household"] = dict(o["household"], fixed_residual=list(residual) + [residual[-1]] * n)
    last = o["capital"][-1]
    assert last["year"] == BASE_END and abs(last["backlog_real_trn"]) < 1e-9, last
    o["capital"] = list(o["capital"]) + [dict(last, year=y) for y in EXTRA]
    rates = dict(o["b3_rates"])
    for y in EXTRA:
        rates[type(next(iter(rates)))(y)] = o["b3_rates"][max(o["b3_rates"], key=int)]
    o["b3_rates"] = rates
    b4 = deepcopy(o["b4_inputs"])
    for block in (b4["annual"], b4["b6"]["renewal"]):
        last_key = max(block, key=int)
        assert int(last_key) == BASE_END
    for y in EXTRA:
        k = type(last_key)(y)
        b4["annual"][k] = deepcopy(b4["annual"][type(last_key)(BASE_END)])
        b4["b6"]["renewal"][k] = b4["b6"]["renewal"][type(last_key)(y - RENEWAL_CYCLE)]
    o["b4_inputs"] = b4
    return o


def demography(out, cells):
    """Trend the age groups and the Japanese population; total = sum of age groups, foreign = total - Japanese."""
    if END == BASE_END:
        return out, cells
    import pandas as pd
    span = BASE_END - TREND_FROM
    for y in (TREND_FROM, BASE_END):
        r = out.loc[y]
        assert abs(r.under15 + r.working_age + r.elderly - r.population) < 1e-3 * r.population
        assert abs(r.japanese + r.foreign - r.population) < 1e-3 * r.population
    keys = ["nationality", "sex", "age_lower"]
    last = cells[cells.year == BASE_END].reset_index(drop=True)
    first = cells[cells.year == TREND_FROM].set_index(keys).persons
    parts = [cells]
    for y in EXTRA:
        part = last.copy()
        part["year"] = y
        if DEMOG == "TREND":
            part["persons"] = [p * (1. + _growth(first.loc[k], p, span)) ** (y - BASE_END)
                               for k, p in zip(zip(*(last[c] for c in keys)), last.persons)]
        parts.append(part)
    cells = pd.concat(parts, ignore_index=True)
    rows = {}
    for y in EXTRA:
        row = {}
        for c in ("under15", "working_age", "elderly", "japanese", "L_used"):
            g = _growth(out.loc[TREND_FROM, c], out.loc[BASE_END, c], span) if DEMOG == "TREND" else 0.
            row[c] = out.loc[BASE_END, c] * (1. + g) ** (y - BASE_END)
        row["population"] = row["under15"] + row["working_age"] + row["elderly"]
        row["foreign"] = row["population"] - row["japanese"]
        assert row["foreign"] >= 0
        row["age75"] = float(cells[(cells.year == y) & (cells.age_lower >= 75)].persons.sum())
        rows[y] = row
    ext = pd.DataFrame.from_dict(rows, orient="index")[list(out.columns)]
    ext.index.name = out.index.name
    return pd.concat([out, ext]), cells


def medical_reference(config, trajectory):
    """Hold the 2055 Japanese age composition and scale it with the extended Japanese population."""
    if END == BASE_END:
        return config
    ref = dict(config["population_reference"])
    base = ref[str(BASE_END)]
    for y in EXTRA:
        k = trajectory[y - 2026]["japanese"] / trajectory[BASE_END - 2026]["japanese"]
        ref[str(y)] = dict(base, **{c: base[c] * k for c in ("japanese_under15", "japanese_working_age", "japanese_elderly")})
    return dict(config, population_reference=ref)


def held(series):
    """The unidentified VAT remainder of the fixed SQ reference: keeps its 2045-2055 average growth."""
    if END == BASE_END:
        return series
    import pandas as pd
    g = _growth(series.loc[TREND_FROM], series.loc[BASE_END], BASE_END - TREND_FROM)
    return pd.concat([series, pd.Series({y: series.loc[BASE_END] * (1. + g) ** (y - BASE_END) for y in EXTRA},
                                        name=series.name)])
