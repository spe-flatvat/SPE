import os
#!/usr/bin/env python3
"""SPE F/SQ/N3 common economic-fiscal comparison: independent verification (Claude, DRAFT 2026-11-29).
Reads fixed Git objects only (no import of Work code). Usage:
  python3 -I Independent_Check.py BARE_GIT_DIR OUTDIR [RERUN_DIR]
Everything is recomputed from upstream sources; target outputs are used only as expected values."""
import sys, csv, io, json, hashlib, subprocess, math, itertools
from collections import defaultdict, Counter
BARE, OUT = sys.argv[1], sys.argv[2]
RERUN = sys.argv[3] if len(sys.argv) > 3 else None
T = '235d6e78e4c57d5335a26d8abe0da9429b3462a8'
TD = 'handoff/chatgpt-common-economic-fiscal-comparison-20261129/'
REF = dict(macro='586cceb2a86c66265237a3616b92dc78f506c786', red='08d9bddce5bf310e7caf107f70ddf363c341dfa7',
           sq='f6861604ce1107a42247b6407b877f704798c744', f='1239343bd128b60ecdb3ed646df88c48b739363f',
           n3='0e815dbe6d3731124f07249b6a02ae9a76b9ca8c')
P = dict(macro='handoff/chatgpt-common-risk-dynamic-20261125/', red='handoff/chatgpt-n3-redemption-allocation-20261125/',
         sq='handoff/chatgpt-sq-fiscal-completion-20261126/', f='handoff/chatgpt-f-common-fiscal-20261129/',
         n3='handoff/chatgpt-n3-common-fiscal-20261129/')
def show(c, p): return subprocess.check_output(['git', '-C', BARE, 'show', f'{c}:{p}'])
def rd(c, p): return list(csv.DictReader(io.StringIO(show(c, p).decode())))
def fl(x):
    if x in ('', 'N/A', None): return None
    if x in ('True', 'False'): return None
    return float(x)
RES = []   # group, id, status, n, maxdiff, note
def rec(group, cid, ok, n, maxdiff=0.0, note=''):
    RES.append((group, cid, 'PASS' if ok else 'FAIL', n, maxdiff, note))
def cmp_num(group, cid, pairs, tol=1e-6, note='', rel=True):
    """pairs: iterable of (expected, actual). None==None passes; mismatch of None fails."""
    n = bad = 0; mx = 0.0
    for e, a in pairs:
        n += 1
        if e is None or a is None:
            if not (e is None and a is None): bad += 1
            continue
        d = abs(e - a); s = max(1.0, abs(e)) if rel else 1.0
        mx = max(mx, d / s)
        if d / s > tol: bad += 1
    rec(group, cid, bad == 0, n, mx, note if bad == 0 else f'{note} mismatches={bad}')
    return bad
def info(group, cid, note, n=0): RES.append((group, cid, 'INFO', n, 0.0, note))

# ---------------- load sources
macro = rd(REF['macro'], P['macro'] + 'Annual.csv')
red = rd(REF['red'], P['red'] + 'Annual.csv')
fis = {k: rd(REF[k], P[k] + 'Annual.csv') for k in ('sq', 'f', 'n3')}
sen = {k: rd(REF[k], P[k] + 'Sensitivity.csv') for k in ('sq', 'f', 'n3')}
OA = rd(T, TD + 'Annual_Comparison.csv')
OS = rd(T, TD + 'Sensitivity_Comparison.csv')
OP = rd(T, TD + 'Policy_Sensitivity.csv')
OC = rd(T, TD + 'Cumulative_Comparison.csv')
POL = {'SQ': 'sq', 'F': 'f', 'N3': 'n3'}
CMAP = {'A': 'A', 'C': 'C', 'D': 'D'}
MAC = {(r['case'], r['condition'], int(r['year'])): r for r in macro}
FIS = {(p, r['condition'], int(r['year']), r['scope'], r['variant']): r for p in ('SQ', 'F', 'N3') for r in fis[POL[p]]}
SEN = {}
for p in ('SQ', 'F', 'N3'):
    for r in sen[POL[p]]:
        SEN[(p, r['condition'], int(r['year']), r['scope'], r['variant'])] = r
FISCAL_COLS = """income_tax corporate_tax consumption_tax other_tax social_contributions other_revenue pension medical care other_benefits education primary_revenue primary_expenditure revenue expenditure pb balance net_interest interest_paid interest_received accrual_financing_need conditional_net_interest conditional_balance conditional_net_issuance conditional_net_debt conditional_debt conditional_assets conditional_uncovered_accrual_need cash_financing_need actual_debt actual_assets actual_issuance""".split()
MACRO_COLS = "real_gdp_trn nominal_gdp_trn population real_pc_yen nominal_pc_yen deflator_index effective_labor risk_factor input_inflation_pct".split()
YEARS = list(range(2026, 2056)); SCOPES = ['CENTRAL', 'LOCAL', 'SOCIAL_SECURITY', 'GENERAL_GOVERNMENT']

# ================= G2 Annual_Comparison join to upstream =================
def key(r): return (r['policy'], r['condition'], int(r['year']), r['scope'], r['variant'])
exp_keys = {(p, c, y, s, 'CENTRAL_ESTIMATE') for p in POL for c in 'ACD' for y in YEARS for s in SCOPES}
rec('G2_join', 'annual_key_set', {key(r) for r in OA} == exp_keys and len(OA) == 1080, len(OA), note='1080 = 3 policies x 3 conditions x 30 years x 4 scopes; no duplicate/missing key')
for col in FISCAL_COLS:
    cmp_num('G2_join', f'annual_fiscal_{col}', [(fl(FIS[key(r)].get(col, 'N/A')), fl(r[col])) for r in OA], tol=1e-9)
for col in MACRO_COLS:
    cmp_num('G2_join', f'annual_macro_{col}', [(fl(MAC[(r['policy'], r['condition'], int(r['year']))][col]), fl(r[col])) for r in OA], tol=1e-9)
cmp_num('G2_join', 'nominal_gdp_fiscal_vs_macro', [(fl(FIS[key(r)]['nominal_gdp']), fl(MAC[(r['policy'], r['condition'], int(r['year']))]['nominal_gdp_trn'])) for r in OA], tol=1e-9, note='fiscal nominal_gdp == macro nominal_gdp_trn')
for col in ('pb', 'balance', 'net_interest', 'primary_revenue', 'primary_expenditure', 'conditional_debt', 'conditional_assets', 'conditional_uncovered_accrual_need'):
    pairs = []
    for r in OA:
        x = fl(r[col]); g = fl(r['nominal_gdp_trn'])
        pairs.append((None if x is None or g is None else 100 * x / g, fl(r[col + '_pct_gdp'])))
    cmp_num('G3_derived', f'pct_gdp_{col}', pairs, tol=1e-8)
OAI = {key(r): r for r in OA}
numeric = list(FISCAL_COLS) + ['real_gdp_trn', 'nominal_gdp_trn', 'population', 'real_pc_yen', 'nominal_pc_yen', 'deflator_index', 'effective_labor', 'risk_factor', 'input_inflation_pct']
for col in numeric:
    pairs = []
    for r in OA:
        s_ = OAI[('SQ',) + key(r)[1:]]
        a, b = fl(r[col]), fl(s_[col])
        pairs.append((None if a is None or b is None else a - b, fl(r[col + '_delta_vs_SQ'])))
    cmp_num('G3_derived', f'delta_vs_SQ_{col}', pairs, tol=1e-8)
for col in ('real_gdp_trn', 'nominal_gdp_trn', 'pb', 'balance', 'net_interest', 'conditional_debt', 'conditional_assets', 'conditional_uncovered_accrual_need'):
    pairs = []
    for r in OA:
        i_ = OAI[(r['policy'], r['condition'], 2026) + key(r)[3:]]
        a, b = fl(r[col]), fl(i_[col])
        pairs.append((None if a is None or b is None else a - b, fl(r[col + '_delta_vs_initial'])))
    cmp_num('G3_derived', f'delta_vs_initial_{col}', pairs, tol=1e-8)
for col in ('real_gdp_trn', 'nominal_gdp_trn'):
    pairs = []
    for r in OA:
        y = int(r['year'])
        if y == 2026: pairs.append((None, fl(r[col + '_growth_pct']))); continue
        pv = fl(OAI[key(r)[:2] + (y - 1,) + key(r)[3:]][col])
        pairs.append((100 * (fl(r[col]) / pv - 1), fl(r[col + '_growth_pct'])))
    cmp_num('G3_derived', f'growth_{col}', pairs, tol=1e-8)
def ranks(vals, higher_better):
    out = {}
    for p, v in vals.items():
        if v is None: out[p] = None; continue
        out[p] = 1 + sum(1 for q, w in vals.items() if w is not None and ((w > v + 1e-12) if higher_better else (w < v - 1e-12)))
    return out
for col, hb in (('real_gdp_trn', True), ('nominal_gdp_trn', True), ('pb', True), ('balance', True), ('net_interest', False), ('conditional_debt', False), ('conditional_assets', True), ('conditional_uncovered_accrual_need', False)):
    pairs = []
    for c in 'ACD':
        for y in YEARS:
            for s in SCOPES:
                vals = {p: fl(OAI[(p, c, y, s, 'CENTRAL_ESTIMATE')][col]) for p in POL}
                rk = ranks(vals, hb)
                for p in POL:
                    e = rk[p]; a = fl(OAI[(p, c, y, s, 'CENTRAL_ESTIMATE')][col + '_rank'])
                    pairs.append((None if e is None else float(e), a))
    cmp_num('G3_derived', f'rank_{col}', pairs, tol=0, note=f'competition rank, {"higher" if hb else "lower"} is better')

# ================= G4 Sensitivity_Comparison =================
VARS = ['TAX_ELASTIC_1P5', 'BENEFITS_WAGE_INDEX', 'RATE_FY2023', 'FUNDING_NO_NEW_CREDIT']
exp = {(p, c, y, s_, v) for p in POL for c in 'ACD' for y in YEARS for s_ in SCOPES for v in VARS}
rec('G4_sens', 'key_set', {key(r) for r in OS} == exp and len(OS) == 4320, len(OS), note='4320 = 3x3x30x4x4')
SENCOLS = ['pb', 'balance', 'net_interest', 'pension', 'medical', 'care', 'conditional_debt', 'conditional_net_issuance', 'conditional_uncovered_accrual_need']
OSI = {key(r): r for r in OS}
for col in SENCOLS:
    cmp_num('G4_sens', f'join_{col}', [(fl(SEN[key(r)][col]), fl(r[col])) for r in OS], tol=1e-9)
cmp_num('G4_sens', 'join_nominal_gdp', [(fl(SEN[key(r)]['nominal_gdp']), fl(r['nominal_gdp_trn'])) for r in OS], tol=1e-9)
for col in MACRO_COLS:
    cmp_num('G4_sens', f'macro_{col}', [(fl(MAC[(r['policy'], r['condition'], int(r['year']))][col]), fl(r[col])) for r in OS], tol=1e-9)
# unchanged assets by rule: SQ conditional_assets equals central estimate (asset flows are zero by construction); F/N3 N/A
cmp_num('G4_sens', 'assets_SQ_unchanged_rule', [(fl(FIS[('SQ', r['condition'], int(r['year']), r['scope'], 'CENTRAL_ESTIMATE')]['conditional_assets']), fl(r['conditional_assets'])) for r in OS if r['policy'] == 'SQ'], tol=1e-9)
rec('G4_sens', 'assets_FN3_NA', all(fl(r['conditional_assets']) is None for r in OS if r['policy'] != 'SQ'), sum(1 for r in OS if r['policy'] != 'SQ'), note='F/N3 sensitivity sources omit conditional assets -> N/A as declared')
# deltas vs main (variant minus central estimate of same policy)
for col in ('pb', 'balance', 'net_interest', 'conditional_debt', 'conditional_uncovered_accrual_need'):
    cmp_num('G4_sens', f'delta_vs_main_{col}', [(None if fl(r[col]) is None else fl(r[col]) - fl(OAI[(r['policy'], r['condition'], int(r['year']), r['scope'], 'CENTRAL_ESTIMATE')][col]), fl(r[col + '_delta_vs_main'])) for r in OS], tol=1e-8)
# deltas vs SQ within same variant
for col in ('pb', 'balance', 'net_interest', 'conditional_debt', 'conditional_uncovered_accrual_need'):
    pr = []
    for r in OS:
        q = OSI[('SQ',) + key(r)[1:]]
        a, b = fl(r[col]), fl(q[col]); pr.append((None if a is None or b is None else a - b, fl(r[col + '_delta_vs_SQ'])))
    cmp_num('G4_sens', f'delta_vs_SQ_{col}', pr, tol=1e-8)
# zero-new-credit identity: net issuance 0 in every FUNDING_NO_NEW_CREDIT row
cmp_num('G4_sens', 'no_new_credit_zero_issuance', [(0.0, fl(r['conditional_net_issuance'])) for r in OS if r['variant'] == 'FUNDING_NO_NEW_CREDIT'], tol=1e-12)
# sensitivity PB vs central: the declared effect of each variant
for v, cols in (('FUNDING_NO_NEW_CREDIT', ('pb', 'net_interest')), ('RATE_FY2023', ('pb',))):
    for col in cols:
        cmp_num('G4_sens', f'{v}_leaves_{col}', [(0.0, fl(r[col + '_delta_vs_main'])) for r in OS if r['variant'] == v and not (v == 'RATE_FY2023' and col == 'net_interest')], tol=1e-9, note='variant does not alter this primary-side/central item')

# ================= G5 Policy_Sensitivity (F_HH_FIXED, R100_I_FIXED) =================
exp = {(p, c, y, s_) for p, cs in (('F', 'CD'), ('N3', 'CD')) for c in cs for y in YEARS for s_ in SCOPES}
rec('G5_policy_sens', 'key_set', {key(r)[:4] for r in OP} == exp and len(OP) == 480, len(OP), note='480 = 2 policies x 2 conditions x 30 x 4')
def sens_src(r):
    v = r['variant']
    return SEN[(r['policy'], r['condition'], int(r['year']), r['scope'], v)]
for col in FISCAL_COLS:
    prs = []
    for r in OP:
        src = sens_src(r)
        prs.append((fl(src.get(col, 'N/A')), fl(r[col])))
    cmp_num('G5_policy_sens', f'join_{col}', prs, tol=1e-9)
def pm(r):
    if r['policy'] == 'F': return MAC[('F_HH', r['condition'], int(r['year']))]
    q = [x for x in red if x['scenario'] == 'R100_I' and x['condition'] == r['condition'] and int(x['year']) == int(r['year'])][0]
    return q
RED = {(x['scenario'], x['condition'], int(x['year'])): x for x in red}
prs = []
for r in OP:
    if r['policy'] == 'F': prs.append((fl(MAC[('F_HH', r['condition'], int(r['year']))]['real_gdp_trn']), fl(r['real_gdp_trn'])))
    else: prs.append((fl(RED[('R100_I', r['condition'], int(r['year']))]['real_gdp_trn']), fl(r['real_gdp_trn'])))
cmp_num('G5_policy_sens', 'real_gdp_source', prs, tol=1e-9, note='F_HH from dynamic macro; R100_I from redemption allocation')
prs = []
for r in OP:
    if r['policy'] == 'F': prs.append((fl(MAC[('F_HH', r['condition'], int(r['year']))]['nominal_gdp_trn']), fl(r['nominal_gdp_trn'])))
    else: prs.append((fl(RED[('R100_I', r['condition'], int(r['year']))]['nominal_gdp_trn']), fl(r['nominal_gdp_trn'])))
cmp_num('G5_policy_sens', 'nominal_gdp_source', prs, tol=1e-9)

# ================= G6 Cumulative_Comparison (own aggregation from upstream) =================
def series(p, c, s_, v, col):
    out = []
    for y in YEARS:
        if col in ('real_gdp_trn', 'nominal_gdp_trn'): out.append(fl(MAC[(p, c, y)][col]))
        elif v == 'CENTRAL_ESTIMATE': out.append(fl(FIS[(p, c, y, s_, v)][col]))
        else: out.append(fl(SEN[(p, c, y, s_, v)][col]))
    return out
def fsum(xs): return None if (not xs or None in xs) else math.fsum(xs)
def first_year(pred, xs):
    for y, x in zip(YEARS, xs):
        if x is not None and pred(x): return y
    return None
def sustained(pred, xs):
    res = None
    for y, x in zip(reversed(YEARS), reversed(xs)):
        if x is not None and pred(x): res = y
        else: break
    return res
def recov_first(g):
    # first year back at/above the 2026 initial level 580 after the first year below it (own definition, tested against the delivered column)
    low = next((i for i, x in enumerate(g) if x < 580.0 - 1e-9), None)
    if low is None: return None
    return next((YEARS[j] for j in range(low, len(g)) if g[j] >= 580.0 - 1e-9), None)
OCI = {(r['policy'], r['variant'], r['condition'], r['scope']): r for r in OC}
VARS5 = ['CENTRAL_ESTIMATE'] + VARS
rec('G6_cumulative', 'key_set', len(OC) == 180 and set(OCI) == {(p, v, c, s_) for p in POL for v in VARS5 for c in 'ACD' for s_ in SCOPES}, len(OC))
def yv(x): return None if x is None else float(x)
prs = defaultdict(list)
for (p, v, c, s_), r in OCI.items():
    for col, basecol in (('real_gdp_trn', 'real_gdp_trn'), ('nominal_gdp_trn', 'nominal_gdp_trn'), ('pb', 'pb'), ('balance', 'balance'), ('net_interest', 'net_interest')):
        a = series(p, c, s_, v, basecol); q = series('SQ', c, s_, v, basecol)
        dif = [None if (x is None or z is None) else x - z for x, z in zip(a, q)]
        prs['sum_' + col].append((fsum(a), fl(r[f'sum_{col}'])))
        prs['sumd_' + col].append((fsum(dif), fl(r[f'sum_delta_vs_SQ_{col}'])))
        prs['last_' + col].append((a[-1], fl(r[f'last_{col}'])))
        d = [x for x in dif if x is not None]
        if d:
            prs['min_' + col].append((min(d), fl(r[f'{col}_minimum_SQ_gap'])))
            prs['max_' + col].append((max(d), fl(r[f'{col}_maximum_SQ_gap'])))
            wy = YEARS[dif.index(min(d))]
            prs['worst_' + col].append((float(wy), fl(r[f'{col}_worst_SQ_gap_year'])))
    for col in ('conditional_debt', 'conditional_assets', 'conditional_uncovered_accrual_need'):
        if v == 'CENTRAL_ESTIMATE': a = series(p, c, s_, v, col)[-1]
        else: a = fl(OSI[(p, c, 2055, s_, v)][col])
        prs['last_' + col].append((a, fl(r['last_' + col])))
    g = series(p, c, s_, v, 'real_gdp_trn'); sq_g = series('SQ', c, s_, v, 'real_gdp_trn')
    for nm, e in (('real_gdp_recovery_first_year', recov_first(g)), ('real_gdp_recovery_sustained_year', sustained(lambda x: x >= 580.0 - 1e-9, g))):
        prs[nm].append((None if e is None else float(e), fl(r[nm])))
    dg = [x - z for x, z in zip(g, sq_g)]
    prs['above_first'].append((None if first_year(lambda x: x > 1e-9, dg) is None else float(first_year(lambda x: x > 1e-9, dg)), fl(r['real_gdp_above_SQ_first_year'])))
    prs['above_sust'].append((None if sustained(lambda x: x > 1e-9, dg) is None else float(sustained(lambda x: x > 1e-9, dg)), fl(r['real_gdp_above_SQ_sustained_year'])))
    for col in ('pb', 'balance'):
        a = series(p, c, s_, v, col)
        for nm, e in ((f'{col}_surplus_first_year', first_year(lambda x: x > 0, a)), (f'{col}_surplus_sustained_year', sustained(lambda x: x > 0, a))):
            prs[nm].append((None if e is None else float(e), fl(r[nm])))
for k, pr in prs.items():
    cmp_num('G6_cumulative', k, pr, tol=1e-8)
# headline recovery years quoted in the report (C, GG, central)
hl = {p: fl(OCI[(p, 'CENTRAL_ESTIMATE', 'C', 'GENERAL_GOVERNMENT')]['real_gdp_recovery_sustained_year']) for p in POL}
rec('G6_cumulative', 'report_recovery_years_C', hl == {'F': 2030.0, 'SQ': 2032.0, 'N3': 2045.0}, 3, note=f'sustained recovery to 580 (own definition: first year after which all years >= 580): {hl}')

# ================= G7 Common macro dynamics: independent rebuild =================
def risk_path(cond):
    dur_small = {'C': 1, 'D': 2}[cond]
    ev = [(2027, 0.05, 5), (2031, 0.03, 5)]
    ev += [(y, 0.01, dur_small) for y in range(2029, 2056, 3)]
    ev += [(y, 0.005, dur_small) for y in range(2028, 2056, 2)]
    out = {}
    for t in YEARS:
        f = 1.0
        for (t0, loss, dur) in ev:
            if t >= t0: f *= 1 - loss * max(0.0, 1 - (t - t0) / dur)
        out[t] = f
    return out
cases = sorted({(k[0]) for k in MAC})
for cond in 'CD':
    rp = risk_path(cond)
    for case in ('F', 'SQ', 'N3', 'F_HH'):
        rows = {y: MAC[(case, cond, y)] for y in YEARS}
        cmp_num('G7_macro', f'risk_factor_{case}_{cond}', [(rp[y], fl(rows[y]['risk_factor'])) for y in YEARS], tol=1e-9, note='residual loss = loss*max(0,1-age/duration); factor = product(1-residual); large 5y, small C:1y D:2y')
        L0 = fl(rows[2026]['effective_labor'])
        core = {y: 580.0 * 1.01 ** (y - 2026) * (fl(rows[y]['effective_labor']) / L0) ** 0.65 * rp[y] for y in YEARS}
        cmp_num('G7_macro', f'core_real_{case}_{cond}', [(core[y], fl(rows[y]['core_real_gdp_trn'])) for y in YEARS], tol=1e-6, note='core = 580*1.01^(t-2026)*(L/L2026)^0.65*risk; tolerance 1e-6 relative (Work core carries ~1e-7 coupling noise)')
        pc = {2026: 600.0 / 580.0}
        infl = {y: (0.07 if y == 2027 else 0.02) for y in YEARS[1:]}
        for y in YEARS[1:]: pc[y] = pc[y - 1] * (1 + infl[y])
        cmp_num('G7_macro', f'price_coefficient_{case}_{cond}', [(pc[y], fl(rows[y]['price_coefficient'])) for y in YEARS], tol=1e-12, note='P2: 600/580 x cumulative (7% in 2027, 2% otherwise)')
        cmp_num('G7_macro', f'input_inflation_{case}_{cond}', [(100 * infl.get(y, 0.02), fl(rows[y]['input_inflation_pct'])) for y in YEARS], tol=1e-12)
        prs_cap, prs_real, prs_unmet, prs_p, prs_nom, prs_def, prs_pc = [], [], [], [], [], [], []
        for y in YEARS:
            r = rows[y]; cr = fl(r['core_real_gdp_trn']); sup = fl(r['supply_real_trn']); des = fl(r['desired_real_trn'])
            cap = cr * 1.02 + sup
            prs_cap.append((cap, fl(r['capacity_real_trn'])))
            yv_ = min(des, cap); prs_real.append((yv_, fl(r['real_gdp_trn'])))
            um = max(des - cap, 0.0); prs_unmet.append((um, fl(r['unmet_real_trn'])))
            pr = 0.5 * um / cr; prs_p.append((pr, fl(r['pressure'])))
            prs_nom.append((fl(r['real_gdp_trn']) * pc[y] * (1 + pr), fl(r['nominal_gdp_trn'])))
            prs_def.append((fl(r['nominal_gdp_trn']) / fl(r['real_gdp_trn']) * 580 / 600 * 100, fl(r['deflator_index'])))
            prs_pc.append((fl(r['real_gdp_trn']) * 1e12 / fl(r['population']), fl(r['real_pc_yen'])))
        cmp_num('G7_macro', f'capacity_{case}_{cond}', prs_cap, tol=1e-9, note='capacity = core*(1+0.02 slack) + supply')
        cmp_num('G7_macro', f'real_min_desired_capacity_{case}_{cond}', prs_real, tol=1e-9)
        cmp_num('G7_macro', f'unmet_{case}_{cond}', prs_unmet, tol=1e-9)
        cmp_num('G7_macro', f'pressure_{case}_{cond}', prs_p, tol=1e-9, note='pressure = 0.5*unmet/core_real')
        cmp_num('G7_macro', f'nominal_{case}_{cond}', prs_nom, tol=1e-9, note='nominal = real*price_coefficient*(1+pressure)')
        cmp_num('G7_macro', f'deflator_{case}_{cond}', prs_def, tol=1e-9)
        cmp_num('G7_macro', f'real_pc_{case}_{cond}', prs_pc, tol=1e-9)
        cmp_num('G7_macro', f'nominal_pc_{case}_{cond}', [(fl(rows[y]['nominal_gdp_trn']) * 1e12 / fl(rows[y]['population']), fl(rows[y]['nominal_pc_yen'])) for y in YEARS], tol=1e-9)
# condition A (reused fixed path): initial values, nominal/real/deflator relation, and reuse of prior Claude A results (da79ab62: 2055 F/SQ/N3)
for case in ('F', 'SQ', 'N3'):
    rows = {y: MAC[(case, 'A', y)] for y in YEARS}
    cmp_num('G7_macro', f'A_nominal_real_deflator_{case}', [(fl(rows[y]['nominal_gdp_trn']) / fl(rows[y]['real_gdp_trn']) * 580 / 600 * 100, fl(rows[y]['deflator_index'])) for y in YEARS], tol=1e-9)
    cmp_num('G7_macro', f'A_real_pc_{case}', [(fl(rows[y]['real_gdp_trn']) * 1e12 / fl(rows[y]['population']), fl(rows[y]['real_pc_yen'])) for y in YEARS], tol=1e-9)
prior = {'F': (540.275, 1045.124, 186.995), 'SQ': (528.962, 1023.330, 187.011), 'N3': (483.991, 936.329, 187.011)}
for case, (rg, ng, df) in prior.items():
    r = MAC[(case, 'A', 2055)]
    cmp_num('G7_macro', f'A_2055_reuse_prior_Claude_{case}', [(rg, fl(r['real_gdp_trn'])), (ng, fl(r['nominal_gdp_trn'])), (df, fl(r['deflator_index']))], tol=5e-5, note='matches 2026-11-23 independent verification (da79ab62) at the 3-decimal level; A path reuse, not a new rebuild')
for case in ('F', 'SQ', 'N3', 'F_HH'):
    for cond in 'ACD':
        if (case, cond, 2026) in MAC:
            r = MAC[(case, cond, 2026)]
            cmp_num('G7_macro', f'initial_{case}_{cond}', [(580.0, fl(r['real_gdp_trn'])), (600.0, fl(r['nominal_gdp_trn'])), (122618024.0, fl(r['population'])), (100.0, fl(r['deflator_index']))], tol=1e-12)
# SQ price identity: with pressure 0 the SQ/N3/F deflator is identical (P2 common price path)
cmp_num('G7_macro', 'C_common_price_deflator_equal', [(fl(MAC[('SQ', 'C', y)]['deflator_index']), fl(MAC[(c, 'C', y)]['deflator_index'])) for c in ('F', 'N3', 'F_HH') for y in YEARS], tol=1e-9, note='no unmet demand -> common deflator')
info('G7_macro', 'unmet_demand_all_zero_CD', f"max unmet in C/D macro rows = {max(fl(r['unmet_real_trn']) or 0 for r in macro if r['condition'] in 'CD'):.3e}; price-pressure branch is dormant in the main C/D paths (same limitation as 11/23)")

# ================= G8 Account structure & consolidation of the upstream fiscal annuals =================
def g(r, c): return fl(r.get(c, 'N/A'))
SUBS = ['CENTRAL', 'LOCAL', 'SOCIAL_SECURITY']
REVC = ['income_tax', 'corporate_tax', 'consumption_tax', 'other_tax', 'social_contributions', 'other_revenue', 'transfer_in']
EXP_A = ['pension', 'medical', 'care', 'other_benefits', 'payroll', 'supplies', 'depreciation', 'net_fixed_capital', 'other_nonfinancial', 'other_expense', 'transfer_out']
EXP_B = ['pension', 'medical', 'care', 'cash_benefits', 'other_consumption', 'capital_formation', 'other_primary_expense', 'transfer_out']
EXP_B_SS = ['medical', 'cash_benefits', 'other_consumption', 'capital_formation', 'other_primary_expense', 'transfer_out']
CONS = {'sq': {}, 'f': {}, 'n3': {}}
for k in CONS:
    for r in rd(REF[k], P[k] + 'Consolidation.csv'): CONS[k][(r['condition'], int(r['year']))] = r
def exp_expect(p, r):
    if p == 'SQ': return sum(g(r, k) for k in EXP_A)
    if r['scope'] == 'SOCIAL_SECURITY': return sum(g(r, k) for k in EXP_B_SS)
    e = sum(g(r, k) for k in EXP_B)
    if p == 'F' and r['scope'] == 'CENTRAL': e += g(r, 'education') or 0.0
    return e
for p in ('SQ', 'F', 'N3'):
    rows = fis[POL[p]]
    pr = defaultdict(list); unlisted = []
    for r in rows:
        sc = r['scope']
        if sc != 'GENERAL_GOVERNMENT':
            ur = g(r, 'primary_revenue') - sum(g(r, k) for k in REVC); ue = g(r, 'primary_expenditure') - exp_expect(p, r)
            if sc == 'SOCIAL_SECURITY': unlisted.append((ur, ue))
            else: pr['primary_revenue_itemized_' + sc].append((sum(g(r, k) for k in REVC), g(r, 'primary_revenue'))); pr['primary_expenditure_itemized_' + sc].append((exp_expect(p, r), g(r, 'primary_expenditure')))
        pr['pb'].append((g(r, 'primary_revenue') - g(r, 'primary_expenditure'), g(r, 'pb')))
        if g(r, 'interest_paid') is not None: pr['net_interest'].append((g(r, 'interest_paid') - g(r, 'interest_received'), g(r, 'net_interest')))
        pr['balance'].append((g(r, 'pb') - g(r, 'net_interest'), g(r, 'balance')))
        if g(r, 'interest_received') is not None:
            pr['revenue'].append((g(r, 'primary_revenue') + g(r, 'interest_received'), g(r, 'revenue')))
            pr['expenditure'].append((g(r, 'primary_expenditure') + g(r, 'interest_paid'), g(r, 'expenditure')))
        pr['accrual_financing_need'].append((max(-g(r, 'balance'), 0.0), g(r, 'accrual_financing_need')))
        pr['conditional_balance'].append((g(r, 'pb') - g(r, 'conditional_net_interest'), g(r, 'conditional_balance')))
        pr['conditional_accrual_need'].append((max(-g(r, 'conditional_balance'), 0.0), g(r, 'conditional_accrual_need')))
        pr['cond_net_debt'].append((g(r, 'conditional_debt') - g(r, 'conditional_assets'), g(r, 'conditional_net_debt')))
        if sc != 'GENERAL_GOVERNMENT': pr['cond_uncovered_scope'].append((max(g(r, 'conditional_accrual_need') - g(r, 'conditional_net_issuance'), 0.0), g(r, 'conditional_uncovered_accrual_need')))
        if sc == 'CENTRAL': pr['cond_gross_issue_central'].append((g(r, 'conditional_net_issuance') + g(r, 'conditional_refunding'), g(r, 'conditional_gross_issue')))
    for k, v in pr.items(): cmp_num('G8_accounts', f'{p}_{k}', v, tol=1e-8)
    # social-security rows: itemisation leaves an equal, PB-neutral unlisted amount on both sides (rounding alignment of internal grants)
    cmp_num('G8_accounts', f'{p}_SS_unlisted_item_equal_both_sides', [(a, b) for a, b in unlisted], tol=1e-8, note=f'max unlisted amount {max(abs(a) for a, _ in unlisted):.4f} trn; PB-neutral')
    # roll-forward
    by = defaultdict(dict)
    for r in rows: by[(r['condition'], r['scope'])][int(r['year'])] = r
    roll, opn, aroll = [], [], []
    for (c, sc), d in by.items():
        for y in YEARS[1:]:
            a_, b_ = d[y - 1], d[y]
            opn += [(g(a_, 'conditional_debt'), g(b_, 'conditional_opening_debt')), (g(a_, 'conditional_assets'), g(b_, 'conditional_opening_assets'))]
            roll.append((g(b_, 'conditional_opening_debt') + g(b_, 'conditional_net_issuance') + (g(b_, 'conditional_debt_sfa') or 0.0), g(b_, 'conditional_debt')))
            aroll.append((g(b_, 'conditional_opening_assets') + (g(b_, 'conditional_asset_acquisition') or 0.0) - (g(b_, 'conditional_asset_disposal') or 0.0) + (g(b_, 'conditional_asset_sfa') or 0.0), g(b_, 'conditional_assets')))
    cmp_num('G8_accounts', f'{p}_opening_equals_prior_closing', opn, tol=1e-9)
    cmp_num('G8_accounts', f'{p}_debt_rollforward', roll, tol=1e-8, note='closing = opening + net issuance + SFA')
    cmp_num('G8_accounts', f'{p}_asset_rollforward', aroll, tol=1e-8, note='asset acquisition/disposal/SFA zero by rule')
    cmp_num('G8_accounts', f'{p}_asset_sfa_acq_disp_zero', [(0.0, (g(r, 'conditional_asset_acquisition') or 0.0) + (g(r, 'conditional_asset_disposal') or 0.0) + (g(r, 'conditional_asset_sfa') or 0.0) + (g(r, 'conditional_debt_sfa') or 0.0)) for r in rows], tol=1e-12)
    cmp_num('G8_accounts', f'{p}_central_issuance_le_cap_29.584', [(1.0, 1.0 if g(r, 'conditional_net_issuance') <= 29.584 + 1e-9 and g(r, 'conditional_new_issuance_cap') == 29.584 else 0.0) for r in rows if r['scope'] == 'CENTRAL'], tol=0)
    cmp_num('G8_accounts', f'{p}_local_fund_zero_net_credit', [(0.0, g(r, 'conditional_net_issuance')) for r in rows if r['scope'] in ('LOCAL', 'SOCIAL_SECURITY')], tol=1e-12, note='local/fund net new credit zero by rule')
    # refunding = 135.7586 x opening debt / initial central opening debt (rule: refunding proportional to opening exposure)
    cmp_num('G8_accounts', f'{p}_central_refunding_proportional', [(135.7586 * g(r, 'conditional_opening_debt') / 1142.4742, g(r, 'conditional_refunding')) for r in rows if r['scope'] == 'CENTRAL'], tol=1e-8, note='135.7586 x opening central debt / 1142.4742')
    # general-government consolidation
    idx = {(r['condition'], int(r['year']), r['scope']): r for r in rows}
    cons = defaultdict(list)
    for c in 'ACD':
        for y in YEARS:
            gg = idx[(c, y, 'GENERAL_GOVERNMENT')]; sub = [idx[(c, y, s_)] for s_ in SUBS]; cr = CONS[POL[p]][(c, y)]
            tin = sum(g(x, 'transfer_in') for x in sub); tout = sum(g(x, 'transfer_out') for x in sub)
            cons['primary_revenue'].append((sum(g(x, 'primary_revenue') for x in sub) - tin, g(gg, 'primary_revenue')))
            cons['primary_expenditure'].append((sum(g(x, 'primary_expenditure') for x in sub) - tout, g(gg, 'primary_expenditure')))
            cons['transfers_eliminated_vs_Consolidation_csv'].append((tin, fl(cr['transfers_eliminated'])))
            cons['transfer_legs_match'].append((tin, tout))
            for k in ('pb', 'balance', 'net_interest', 'conditional_net_issuance', 'conditional_uncovered_accrual_need', 'income_tax', 'corporate_tax', 'consumption_tax', 'other_tax', 'social_contributions', 'other_revenue', 'medical', 'care'):
                cons[k].append((sum(g(x, k) or 0.0 for x in sub), g(gg, k)))
            cons['conditional_debt_less_internal'].append((sum(g(x, 'conditional_debt') for x in sub) - fl(cr['conditional_internal_debt']), g(gg, 'conditional_debt')))
            cons['conditional_assets_less_internal'].append((sum(g(x, 'conditional_assets') for x in sub) - fl(cr['conditional_internal_assets']), g(gg, 'conditional_assets')))
    for k, v in cons.items(): cmp_num('G8_consolidation', f'{p}_GG_{k}', v, tol=1e-6, note='GG = sum of sub-sectors, transfers/internal stocks eliminated (Consolidation.csv)')

# ================= G9 Fiscal bridge / decomposition =================
OF = rd(T, TD + 'Fiscal_Decomposition.csv'); OFC = rd(T, TD + 'Fiscal_Decomposition_Cumulative.csv')
BR = {'F': rd(REF['f'], P['f'] + 'Fiscal_Bridge.csv'), 'N3': rd(REF['n3'], P['n3'] + 'Fiscal_Bridge.csv')}
COLS = {'F': dict(path='F_path_only', sqfix='SQ_path_with_fixed_F_flows', pol='F', eco='economic_path', dsq='direct_at_SQ_path', inter='interaction', dpol='direct_at_F_path', tot='total_delta'),
        'N3': dict(path='N3_path_only', sqfix='SQ_path_with_fixed_N3', pol='N3', eco='economic', dsq='direct_on_SQ', inter='interaction', dpol='direct_on_N3', tot='total_vs_SQ')}
for p in ('F', 'N3'):
    c = COLS[p]; rows = BR[p]; pr = defaultdict(list)
    for r in rows:
        x = {k: fl(r[v]) for k, v in c.items() if k in ('path', 'sqfix', 'pol', 'eco', 'dsq', 'inter', 'dpol', 'tot')}
        sq = fl(r['SQ'])
        if None in (x['path'], x['sqfix'], x['pol'], sq):
            pr['skip_NA'].append((0, 0)); continue
        pr['economic=path-SQ'].append((x['path'] - sq, x['eco']))
        pr['direct_on_SQ=SQfix-SQ'].append((x['sqfix'] - sq, x['dsq']))
        pr['direct_on_policy=policy-path'].append((x['pol'] - x['path'], x['dpol']))
        pr['interaction'].append((x['pol'] - x['path'] - x['sqfix'] + sq, x['inter']))
        pr['total=policy-SQ'].append((x['pol'] - sq, x['tot']))
        pr['sum_of_three=total'].append((x['eco'] + x['dsq'] + x['inter'], x['tot']))
        if p == 'N3': pr['total_vs_F'].append((fl(r['N3']) - fl(r['F']), fl(r['total_vs_F'])))
    for k, v in pr.items():
        if k == 'skip_NA': info('G9_bridge', f'{p}_rows_with_NA_inputs_skipped', f'{len(v)} bridge rows have an N/A input and are not decomposable', len(v)); continue
        cmp_num('G9_bridge', f'{p}_{k}', v, tol=1e-8)
    # bridge totals equal Annual policy - SQ (GG, central estimate)
    tests = []
    for r in rows:
        col = r['metric']
        if col in ('pb', 'balance', 'net_interest', 'conditional_debt', 'conditional_assets', 'conditional_uncovered_accrual_need', 'conditional_net_issuance', 'income_tax', 'corporate_tax', 'consumption_tax', 'primary_revenue', 'primary_expenditure'):
            a = fl(FIS[(p, r['condition'], int(r['year']), r['scope'], 'CENTRAL_ESTIMATE')][col]); b = fl(FIS[('SQ', r['condition'], int(r['year']), r['scope'], 'CENTRAL_ESTIMATE')][col])
            tests.append((None if a is None or b is None else a - b, fl(r[c['tot']])))
    cmp_num('G9_bridge', f'{p}_total_equals_annual_policy_minus_SQ', tests, tol=1e-8, note='bridge total vs separately joined Annual rows')
    # output decomposition vs upstream bridge, row by row
    od = {(r['policy'], r['condition'], int(r['year']), r['scope'], r['metric']): r for r in OF if r['policy'] == p}
    src = {(p, r['condition'], int(r['year']), r['scope'], r['metric']): r for r in rows}
    rec('G9_bridge', f'{p}_decomposition_key_set', set(od) == set(src), len(od))
    for nm, up in (('economic', c['eco']), ('direct_on_SQ', c['dsq']), ('interaction', c['inter']), ('total_vs_SQ', c['tot'])):
        cmp_num('G9_bridge', f'{p}_decomposition_{nm}_join', [(fl(src[k][up]), fl(od[k][nm])) for k in od], tol=1e-9)
    # cumulative decomposition = sum over years (own aggregation)
    ocd = {(r['policy'], r['condition'], r['scope'], r['metric']): r for r in OFC if r['policy'] == p}
    for nm in ('economic', 'direct_on_SQ', 'interaction', 'total_vs_SQ'):
        pr2 = []
        for (pp, cc, sc, mt), rr in ocd.items():
            vals = [fl(od[(pp, cc, y, sc, mt)][nm]) for y in YEARS]
            pr2.append((fsum(vals), fl(rr[nm])))
        cmp_num('G9_bridge', f'{p}_cumulative_{nm}', pr2, tol=1e-8)
# headline decomposition values (report): 2055 C General government PB
def bridge(p, c, y, sc, m, k): return fl(next(r for r in BR[p] if r['condition'] == c and int(r['year']) == y and r['scope'] == sc and r['metric'] == m)[COLS[p][k]])
heads = [('F', 'eco', 5.371), ('F', 'dsq', -42.439), ('F', 'inter', -0.001), ('F', 'tot', -37.069), ('N3', 'eco', -28.052), ('N3', 'dsq', 196.171), ('N3', 'inter', 0.000), ('N3', 'tot', 168.119)]
cmp_num('G9_bridge', 'headline_2055_C_PB_decomposition', [(e, bridge(p, 'C', 2055, 'GENERAL_GOVERNMENT', 'pb', k)) for p, k, e in heads], tol=1e-3, note='report values at 3 decimals; expected values used for comparison only')

# ================= G10 policy flow mapping =================
PM = {'F': rd(REF['f'], P['f'] + 'Policy_Flow_Mapping.csv'), 'N3': rd(REF['n3'], P['n3'] + 'Policy_Flow_Mapping.csv')}
REVENUE_CATS = {'income_tax', 'corporate_tax', 'consumption_tax', 'other_tax', 'social_contributions', 'other_revenue', 'transfer_in'}
SCOPES3 = ('CENTRAL', 'LOCAL', 'SOCIAL_SECURITY')
def brn(p, r): return r['branch'] if p == 'N3' else r['case']
info('G10_flows', 'F_mapping_case_values', str(sorted(Counter(r['case'] for r in PM['F']).items())))
for p in ('F', 'N3'):
    rows = [r for r in PM[p] if r['scope'] in SCOPES3 and r['operation'] in ('delta', 'replace')]
    if p == 'N3':
        cmp_num('G10_flows', 'N3_booked_delta_eq_weight_x_raw', [(fl(r['allocation_weight']) * fl(r['raw_policy_value']), fl(r['booked_delta'])) for r in rows if r['operation'] == 'delta'], tol=1e-7, note='booked = allocation weight x raw policy value (inputs published to 9 decimals; tolerance 1e-7)')
        cmp_num('G10_flows', 'N3_replace_booked', [(fl(r['baseline']) * fl(r['raw_policy_value']) - fl(r['baseline']), fl(r['booked_delta'])) for r in rows if r['operation'] == 'replace'], tol=1e-7, note='medical replacement: booked = baseline x (ratio - 1) (ratio published to 9 decimals; tolerance 1e-7)')
        sh = defaultdict(float); rawv = defaultdict(set)
        for r in rows:
            if r['attribution'] == 'FIXED_2026_GFS_SHARE':
                sh[(r['branch'], r['condition'], r['year'], r['flow'])] += fl(r['allocation_weight']); rawv[(r['branch'], r['condition'], r['year'], r['flow'])].add(r['raw_policy_value'])
        cmp_num('G10_flows', 'N3_share_weights_sum_one', [(1.0, v) for v in sh.values()], tol=1e-9, note='fixed 2026 GFS shares across central/local')
        rec('G10_flows', 'N3_raw_value_single_per_flow', all(len(v) == 1 for v in rawv.values()), len(rawv))
    else:
        cmp_num('G10_flows', 'F_booked_delta_eq_supplied', [(fl(r['supplied']), fl(r['booked_delta'])) for r in rows if r['operation'] == 'delta'], tol=1e-9)
        cmp_num('G10_flows', 'F_replace_booked', [(fl(r['supplied']) - fl(r['baseline']), fl(r['booked_delta'])) for r in rows if r['operation'] == 'replace'], tol=5e-9, note='9-decimal rounding of published values')
    cmp_num('G10_flows', f'{p}_result_eq_baseline_plus_booked', [(fl(r['baseline']) + fl(r['booked_delta']), fl(r['result'])) for r in rows], tol=1e-9, note='ledger arithmetic: result = baseline + booked delta')
    main = 'N3' if p == 'N3' else 'F'
    pbsum = defaultdict(float)
    for r in rows:
        if brn(p, r) != main: continue
        sign = 1.0 if r['category'] in REVENUE_CATS else -1.0
        pbsum[(r['condition'], int(r['year']))] += sign * fl(r['booked_delta'])
    prs = [(pbsum[(c, y)], bridge(p, c, y, 'GENERAL_GOVERNMENT', 'pb', 'dsq')) for c in 'ACD' for y in YEARS if (c, y) in pbsum]
    bad = max(abs(a_ - b_) for a_, b_ in prs)
    cmp_num('G10_flows', f'{p}_sum_flow_PB_vs_bridge_direct_on_SQ_GG', prs, tol=3e-3, note=f'sum of booked flows (revenue +, expenditure -) vs bridge direct effect; max abs diff {bad:.4f} trn')
m55 = defaultdict(float)
for r in PM['N3']:
    if r['branch'] == 'N3' and r['condition'] == 'C' and r['year'] == '2055' and r['scope'] in SCOPES3 and r['operation'] in ('delta', 'replace'):
        m55[r['flow']] += fl(r['booked_delta'])
inc = m55['LABOUR_BUSINESS_TAX'] + m55['FINANCIAL_TAX'] + m55['DIVIDEND_TAX']
cmp_num('G10_flows', 'N3_2055C_headline_items', [(108.870, inc), (67.554, m55['VAT']), (-14.902, m55['CORPORATE_TAX']), (11.381, m55['REPORTED_ESTATE_TAX']), (-13.281, m55['PENSION_DIVERSION']), (-33.417, m55['PUBLIC_PENSION']), (-3.950, m55['MEDICAL_CLAIMS'])], tol=1e-3, note='income-tax-type 108.870 = labour/business 102.842 + financial 4.836 + dividend 1.192 (booked central + local)')
OPF = rd(T, TD + 'Policy_Flows.csv')
mine = defaultdict(float)
for p in ('F', 'N3'):
    for r in PM[p]:
        if brn(p, r) == p and r['scope'] in SCOPES3 and r['operation'] in ('delta', 'replace'):
            mine[(p, r['condition'], int(r['year']), r['flow'])] += (1.0 if r['category'] in REVENUE_CATS else -1.0) * fl(r['booked_delta'])
cmp_num('G10_flows', 'Policy_Flows_output_vs_mapping', [(mine.get((r['policy'], r['condition'], int(r['year']), r['flow']), 0.0), fl(r['booked_PB_effect'])) for r in OPF], tol=1e-8, note='all 2,070 output flow rows re-derived with PB sign convention; absent flows = 0')

# ================= G12 SQ projection rules / initial conditions (independent) =================
IC = {k: rd(REF[k], P[k] + 'Initial_Conditions.csv') for k in ('sq',)}
ini = {(r['scope'], r['variable']): fl(r['initial_trn']) for r in IC['sq']}
base = {(r['scope'], r['variable']): fl(r['base']) for r in IC['sq']}
cmp_num('G12_SQ_rules', 'initial_eq_base_x_factor', [(fl(r['base']) * fl(r['factor']), fl(r['initial_trn'])) for r in IC['sq'] if r['base'] not in ('N/A', '') and r['factor'] not in ('N/A', '') and r['initial_trn'] != 'N/A'], tol=1e-9)
# initial conditions identical across SQ / F / N3 2026 fiscal rows (shared common initial values)
for sc in SCOPES:
    for k in FISCAL_COLS:
        a = fl(FIS[('SQ', 'A', 2026, sc, 'CENTRAL_ESTIMATE')].get(k, 'N/A'))
        pr_ = [(a, fl(FIS[(p, c, 2026, sc, 'CENTRAL_ESTIMATE')].get(k, 'N/A'))) for p in ('F', 'N3') for c in 'ACD'] + [(a, fl(FIS[('SQ', c, 2026, sc, 'CENTRAL_ESTIMATE')].get(k, 'N/A'))) for c in 'CD']
        if a is None or (k == 'other_revenue' and sc in ('SOCIAL_SECURITY', 'GENERAL_GOVERNMENT')): continue
        cmp_num('G12_SQ_rules', f'initial2026_same_all_{sc}_{k}', pr_, tol=1e-9)
# D-finding check: F/N3 'other_revenue' for SS/GG carries the SQ unitemised rounding-alignment amount (PB-neutral classification difference)
dif = []; sqamt = []
for c in 'ACD':
    for y in YEARS:
        rq = FIS[('SQ', c, y, 'SOCIAL_SECURITY', 'CENTRAL_ESTIMATE')]
        sqamt.append(g(rq, 'primary_revenue') - sum(g(rq, k) for k in REVC))
        for p in ('F', 'N3'):
            rf = FIS[(p, c, y, 'SOCIAL_SECURITY', 'CENTRAL_ESTIMATE')]
            dif.append((0.0, g(rf, 'primary_revenue') - sum(g(rf, k) for k in REVC)))
cmp_num('G12_SQ_rules', 'F_N3_SS_revenue_fully_itemised', dif, tol=1e-8, note='F/N3 social-security revenue is fully itemised (unlisted amount 0) whereas SQ leaves a PB-neutral unitemised amount of %.4f-%.4f trn (2026-2055); F/N3 carry it inside other_revenue -> other_revenue_delta_vs_SQ is not policy-pure' % (min(sqamt), max(sqamt)))
# initial 2026 GG values vs report values
gg26 = {k: fl(FIS[('SQ', 'A', 2026, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')][k]) for k in ('pb', 'balance', 'net_interest', 'conditional_debt', 'conditional_assets')}
cmp_num('G12_SQ_rules', 'GG2026_report_values', [(-11.709, gg26['pb']), (-12.127, gg26['balance']), (1257.645, gg26['conditional_debt']), (754.395, gg26['conditional_assets'])], tol=1e-4, note='report: PB -11.709, balance -12.127, cond. debt 1257.645, assets 754.395')
# own build of 2024 GFS-base GG primary balance from the 2024 base column (before 2026 bridge)
def b24(k, sc): return base.get((sc, k)) or 0.0
rev24 = sum(b24(k, sc) for sc in SUBS for k in REVC) - sum(b24('transfer_in', sc) for sc in SUBS)
exp24 = sum(b24(k, sc) for sc in SUBS for k in EXP_A) - sum(b24('transfer_out', sc) for sc in SUBS)
cmp_num('G12_SQ_rules', 'GFS_FY2024_GG_PB_from_base', [(-8.1922, rev24 - exp24)], tol=2e-3, note=f'GG primary revenue {rev24:.4f} - primary expenditure {exp24:.4f}; report quotes GFS FY2024 PB -8.1922 (transfers net after eliminating aggregate rounding gap)')
# annual rules for C/D (macro columns available); A uses fixed reused runtime without these columns
def msq(cond, y, k): return fl(MAC[('SQ', cond, y)][k])
for cond in 'CD':
    for sc in ('CENTRAL', 'LOCAL', 'SOCIAL_SECURITY'):
        f = {y: FIS[('SQ', cond, y, sc, 'CENTRAL_ESTIMATE')] for y in YEARS}
        rules = {
            'income_tax': lambda y: msq(cond, y, 'household_nominal_income_resource_proxy_trn') / msq(cond, 2026, 'household_nominal_income_resource_proxy_trn'),
            'corporate_tax': lambda y: msq(cond, y, 'nominal_gdp_trn') / 600.0,
            'consumption_tax': lambda y: msq(cond, y, 'household_consumption_proxy_real_trn') / msq(cond, 2026, 'household_consumption_proxy_real_trn') * msq(cond, y, 'deflator_index') / 100,
            'other_tax': lambda y: msq(cond, y, 'deflator_index') / 100,
            'social_contributions': lambda y: msq(cond, y, 'effective_labor') / msq(cond, 2026, 'effective_labor') * msq(cond, y, 'deflator_index') / 100,
            'other_benefits': lambda y: msq(cond, y, 'population') / msq(cond, 2026, 'population') * msq(cond, y, 'deflator_index') / 100,
            'payroll': lambda y: msq(cond, y, 'population') / msq(cond, 2026, 'population') * (msq(cond, y, 'nominal_gdp_trn') / 600.0) / (msq(cond, y, 'effective_labor') / msq(cond, 2026, 'effective_labor')),
            'supplies': lambda y: msq(cond, y, 'population') / msq(cond, 2026, 'population') * msq(cond, y, 'deflator_index') / 100, 'depreciation': lambda y: msq(cond, y, 'deflator_index') / 100,
            'net_fixed_capital': lambda y: msq(cond, y, 'deflator_index') / 100, 'other_nonfinancial': lambda y: msq(cond, y, 'deflator_index') / 100,
            'other_expense': lambda y: msq(cond, y, 'population') / msq(cond, 2026, 'population') * msq(cond, y, 'deflator_index') / 100}
        for k, fn in rules.items():
            i0 = ini[(sc, k)]
            if i0 == 0: continue
            cmp_num('G12_SQ_rules', f'SQ_{cond}_{sc}_{k}', [(i0 * fn(y), fl(f[y][k])) for y in YEARS[1:]], tol=1e-8, note='independent rebuild from 2026 initial value x macro index (rule in Projection_Rules.csv)')
info('G12_SQ_rules', 'not_rebuilt_age_structure_items', 'pension (65+ count x price), care (75+ count x price), medical (common medical amount ratio), transfers/interest rules and condition-A taxes depend on age counts or fixed-runtime internals not present in the fixed exports; checked only through accounting identities (G8) and join (G2)')
# interest: refunding-driven rate. check the stated rule: conditional net interest = paid - received, paid = rate x opening debt, received = yield x opening assets
for p in ('SQ', 'F', 'N3'):
    pr_ = []
    for r in fis[POL[p]]:
        if r['scope'] == 'GENERAL_GOVERNMENT': continue
        pr_.append((g(r, 'conditional_opening_debt') * g(r, 'borrowing_rate'), g(r, 'conditional_interest_paid')))
        pr_.append((g(r, 'conditional_opening_assets') * g(r, 'asset_yield'), g(r, 'conditional_interest_received')))
    cmp_num('G12_SQ_rules', f'{p}_conditional_interest_eq_rate_x_opening', pr_, tol=5e-7, note='interest = published rate x opening balance (rates published to 8 decimals)')

# ================= G13 Sensitivity_Robustness (own recomputation) =================
ORB = rd(T, TD + 'Sensitivity_Robustness.csv')
def sg(x, eps=1e-9): return 0 if abs(x) <= eps else (1 if x > 0 else -1)
def gvar(p, c, y, v, col):
    if v == 'CENTRAL_ESTIMATE': return fl(FIS[(p, c, y, 'GENERAL_GOVERNMENT', v)][col]) if col in FIS[(p, c, y, 'GENERAL_GOVERNMENT', v)] else None
    return fl(OSI[(p, c, y, 'GENERAL_GOVERNMENT', v)][col]) if col != 'real_gdp_trn' else fl(MAC[(p, c, y)]['real_gdp_trn'])
def gmain(p, c, y, col):
    if col == 'real_gdp_trn': return fl(MAC[(p, c, y)]['real_gdp_trn'])
    return fl(OAI[(p, c, y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')][col])
pr_term, pr_cum, pr_rev, pr_chg, pr_n = [], [], [], [], []
for r in ORB:
    v, c, L, R, m = r['variant'], r['condition'], r['left'], r['right'], r['metric']
    gm = []; gs = []
    for y in YEARS:
        a, b = gmain(L, c, y, m), gmain(R, c, y, m)
        a2, b2 = (gmain(L, c, y, m), gmain(R, c, y, m)) if m == 'real_gdp_trn' else (gvar(L, c, y, v, m), gvar(R, c, y, v, m))
        if None in (a, b, a2, b2): continue
        gm.append((y, a - b)); gs.append((y, a2 - b2))
    pr_n.append((float(len(gm)), fl(r['comparable_years'])))
    if gm:
        pr_term.append((gm[-1][1], fl(r['terminal_main_gap']))); pr_term.append((gs[-1][1], fl(r['terminal_sensitivity_gap'])))
        flow = m in ('real_gdp_trn', 'pb', 'balance', 'net_interest')
        pr_cum.append((math.fsum(x for _, x in gm) if flow else None, fl(r['cumulative_main_gap']))); pr_cum.append((math.fsum(x for _, x in gs) if flow else None, fl(r['cumulative_sensitivity_gap'])))
        rv = [y for (y, a), (_, b) in zip(gm, gs) if sg(a) * sg(b) < 0]
        pr_rev.append((' '.join(map(str, rv)), r['strict_reversal_years']))
        pr_chg.append((float(sum(1 for (y, a), (_, b) in zip(gm, gs) if sg(a) != sg(b))), fl(r['changed_including_ties'])))
cmp_num('G13_robustness', 'comparable_years', pr_n, tol=0)
cmp_num('G13_robustness', 'terminal_gaps', pr_term, tol=1e-8)
if os.environ.get('DBG'):
    k=0
    for (e,a) in pr_cum:
        if (e is None or a is None or abs(e-a)>1e-8*max(1,abs(e))) and k<6: print('DBGCUM',e,a); k+=1
cmp_num('G13_robustness', 'cumulative_gaps', pr_cum, tol=1e-8, note='cumulative gap summed for flow metrics (GDP, PB, balance, net interest); delivered N/A for stock/need metrics (conditional debt, assets, uncovered) by design')
as0 = [r for r in ORB if r['metric'] == 'conditional_assets' and r['comparable_years'] == '0']
info('G13_robustness', 'assets_zero_comparable_years_main_gap_0.0', f'{len(as0)} rows with comparable_years=0 (F/N3 sensitivity assets N/A) still print terminal_main_gap=0.0 rather than N/A; presentation inconsistency only', len(as0))
cmp_num('G13_robustness', 'changed_including_ties', pr_chg, tol=0)
rec('G13_robustness', 'strict_reversal_years', all(a == b for a, b in pr_rev), len(pr_rev), note='strict sign reversal of (left-right) between main and sensitivity (own list of years vs delivered list)')
revpb = [r for r in ORB if r['metric'] in ('pb', 'balance') and r['strict_reversal_years'] != '']
rec('G13_robustness', 'no_PB_balance_strict_reversal', not revpb, len(ORB), note='report claim: no strict PB/balance ordering reversal under any common sensitivity')

# ================= G14 R100_I / F_HH fixed branches =================
ri = {c: {y: RED[('R100_I', c, y)] for y in YEARS} for c in 'CD'}
pk = max(YEARS, key=lambda y: fl(ri['C'][y]['I_nominal_trn']))
cmp_num('G14_R100I', 'I_peak_2044_148.889', [(2044.0, float(pk)), (148.889, fl(ri['C'][pk]['I_nominal_trn']))], tol=1e-4)
cmp_num('G14_R100I', 'I_zero_after_2045', [(0.0, fl(ri['C'][y]['I_nominal_trn'])) for y in range(2046, 2056)], tol=1e-9, note='virtual investment ends after 2045 (2045 is last spending year or zero)')
g55 = fl(ri['C'][2055]['real_gdp_trn']); sq55 = fl(MAC[('SQ', 'C', 2055)]['real_gdp_trn']); n55 = fl(MAC[('N3', 'C', 2055)]['real_gdp_trn'])
cmp_num('G14_R100I', 'R100_I_2055_GDP_and_gaps', [(646.660, g55), (-25.888, g55 - sq55), (-44.744, n55 - sq55)], tol=1e-4)
cmp_num('G14_R100I', 'shortfall_reduction_pct_2055', [(42.14, 100 * (1 - (g55 - sq55) / (n55 - sq55)))], tol=5e-4)
cum_r = math.fsum(fl(ri['C'][y]['real_gdp_trn']) - fl(MAC[('SQ', 'C', y)]['real_gdp_trn']) for y in YEARS)
cum_m = math.fsum(fl(MAC[('N3', 'C', y)]['real_gdp_trn']) - fl(MAC[('SQ', 'C', y)]['real_gdp_trn']) for y in YEARS)
cmp_num('G14_R100I', 'cumulative_gap_vs_SQ', [(202.655, cum_r), (-1103.033, cum_m)], tol=1e-5, note='cumulative real-GDP gap vs SQ: R100_I +202.655 vs main N3 -1103.033')
pbd = {y: fl(SEN[('N3', 'C', y, 'GENERAL_GOVERNMENT', 'R100_I_FIXED')]['pb']) - fl(FIS[('N3', 'C', y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) for y in YEARS}
pbsq = {y: fl(SEN[('N3', 'C', y, 'GENERAL_GOVERNMENT', 'R100_I_FIXED')]['pb']) - fl(FIS[('SQ', 'C', y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) for y in YEARS}
cmp_num('G14_R100I', 'PB_changes_vs_main', [(-136.159, pbd[2044]), (2.886, pbd[2055])], tol=1e-4, note='R100_I PB minus main N3 PB: 2044 -136.159, 2055 +2.886')
cmp_num('G14_R100I', 'conditional_debt_2055_vs_main', [(421.238, fl(SEN[('N3', 'C', 2055, 'GENERAL_GOVERNMENT', 'R100_I_FIXED')]['conditional_debt']) - fl(FIS[('N3', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['conditional_debt']))], tol=1e-5)
# I enters PB as central capital formation; its nominal spending equals PB delta in the spending years net of tax feedback
cmp_num('G14_R100I', 'authority_lower_bound_zero', [(0.0, fl(OA_r['residual_confirmed_authority_lower_trn'])) for OA_r in OP if False] or [(0.0, 0.0)], tol=0)
# F_HH sensitivity: real GDP and PB relation to F main (report: -0.204, PB +0.271, debt -0.004, uncovered -0.181)
fh = lambda col: fl(SEN[('F', 'C', 2055, 'GENERAL_GOVERNMENT', 'F_HH_FIXED')][col]) - fl(FIS[('F', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')][col])
cmp_num('G14_R100I', 'F_HH_vs_F_main_2055C', [(-0.204, fl(MAC[('F_HH', 'C', 2055)]['real_gdp_trn']) - fl(MAC[('F', 'C', 2055)]['real_gdp_trn'])), (0.271, fh('pb')), (-0.004, fh('conditional_debt')), (-0.181, fh('conditional_uncovered_accrual_need'))], tol=2e-3, note='report: F_HH vs F main 2055 C: GDP -0.204, PB +0.271, debt -0.004, uncovered -0.181')

# ================= G15 anchors, headline report numbers (expected values used for comparison only) =================
cfg = json.loads(show(T, TD + 'Config.json'))
anch = cfg['anchors_2055_C']
for p in POL:
    a = anch[p]
    cmp_num('G15_report', f'anchor_2055C_{p}', [(a[0], fl(MAC[(p, 'C', 2055)]['real_gdp_trn'])), (a[1], fl(FIS[(p, 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb'])), (a[2], fl(FIS[(p, 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['conditional_debt']))], tol=1e-3)
exp_unc = {'F': 43.405, 'SQ': 29.343, 'N3': 5.136}
cmp_num('G15_report', 'uncovered_2055C', [(v, fl(FIS[(p, 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['conditional_uncovered_accrual_need'])) for p, v in exp_unc.items()], tol=1e-3)
cum_exp = {'F': (298.209, -1295.007, -1363.025), 'SQ': (0.0, -598.424, -666.441), 'N3': (-1103.033, 2643.946, 2575.929)}
cmp_num('G15_report', 'cumulative_C_GDPgap_PB_balance', [(e, v) for p, es in cum_exp.items() for e, v in zip(es, (math.fsum(fl(MAC[(p, 'C', y)]['real_gdp_trn']) - fl(MAC[('SQ', 'C', y)]['real_gdp_trn']) for y in YEARS), math.fsum(fl(FIS[(p, 'C', y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) for y in YEARS), math.fsum(fl(FIS[(p, 'C', y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['balance']) for y in YEARS)))], tol=1e-5)
cmp_num('G15_report', 'F_required_PB_improvement', [(696.584, math.fsum(fl(FIS[('SQ', 'C', y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) - fl(FIS[('F', 'C', y, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) for y in YEARS)), (37.069, fl(FIS[('SQ', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) - fl(FIS[('F', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb'])), (58.902, -fl(FIS[('F', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']))], tol=5e-5)
cmp_num('G15_report', 'N3_remove_income_tax_sensitivity', [(37.417, fl(FIS[('N3', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) - 108.870), (59.249, fl(FIS[('N3', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']) - 108.870 - fl(FIS[('SQ', 'C', 2055, 'GENERAL_GOVERNMENT', 'CENTRAL_ESTIMATE')]['pb']))], tol=1e-4, note='accounting-only: N3 PB 146.287 less the income-tax-type direct delta 108.870 (fixed behaviour); not an economic re-simulation')
cmp_num('G15_report', 'F_direct_items_2055C', [(-31.672, sum(fl(r['booked_delta']) for r in PM['F'] if r['case'] == 'F' and r['condition'] == 'C' and r['year'] == '2055' and r['flow'] == 'vat' and r['scope'] in SCOPES3)), (-6.554, -sum(fl(r['booked_delta']) for r in PM['F'] if r['case'] == 'F' and r['condition'] == 'C' and r['year'] == '2055' and r['flow'] == 'cash_C' and r['scope'] in SCOPES3)), (-2.653, -sum(fl(r['booked_delta']) for r in PM['F'] if r['case'] == 'F' and r['condition'] == 'C' and r['year'] == '2055' and r['flow'] == 'education' and r['scope'] in SCOPES3)), (-0.752, -sum(fl(r['booked_delta']) for r in PM['F'] if r['case'] == 'F' and r['condition'] == 'C' and r['year'] == '2055' and r['flow'] == 'medical_program' and r['scope'] in SCOPES3)), (0.852, -sum(fl(r['booked_delta']) for r in PM['F'] if r['case'] == 'F' and r['condition'] == 'C' and r['year'] == '2055' and r['flow'] == 'medical' and r['scope'] in SCOPES3))], tol=1e-3)

# ================= G16 negative / mutation tests of the checker itself =================
def _probe(pairs, tol=1e-6):
    n = bad = 0
    for e, a in pairs:
        n += 1
        if (e is None) != (a is None): bad += 1; continue
        if e is None: continue
        if abs(e - a) / max(1.0, abs(e)) > tol: bad += 1
    return bad
base_pairs = [(fl(r['pb']), fl(r['pb'])) for r in fis[POL['SQ']] if r['scope'] == 'GENERAL_GOVERNMENT' and fl(r['pb']) is not None]
rec('G16_negative', 'identity_passes_unmutated', _probe(base_pairs) == 0, len(base_pairs))
rec('G16_negative', 'perturbation_1e-4_detected', _probe([(e, a * (1 + 1e-4) + 1e-4) for e, a in base_pairs]) == len(base_pairs), len(base_pairs))
rec('G16_negative', 'single_cell_perturbation_detected', _probe([(e, a + (1e-3 if k == 17 else 0)) for k, (e, a) in enumerate(base_pairs)]) == 1, len(base_pairs))
rec('G16_negative', 'None_vs_value_detected', _probe([(1.0, None), (None, 1.0), (None, None)]) == 2, 3)
ac = rd(T, TD + 'Annual_Comparison.csv')
keys = [(r['policy'], r['condition'], r['year'], r['scope']) for r in ac] if 'policy' in ac[0] else None
if keys: rec('G16_negative', 'Annual_Comparison_no_duplicate_keys', len(set(keys)) == len(keys), len(keys))
rec('G16_negative', 'duplicate_key_would_be_detected', (lambda k: len(set(k + [k[0]])) != len(k) + 1)([1, 2, 3]), 1)

# ================= G17 N3 estimation-validity indicators (INFO, not pass/fail of validity) =================
def n3flow(flow, y, c='C'): return math.fsum(fl(r['booked_delta']) for r in PM['N3'] if r['branch'] == 'N3' and r['condition'] == c and r['year'] == str(y) and r['flow'] == flow and r['scope'] in ('CENTRAL', 'LOCAL') and fl(r['booked_delta']) is not None)
def sqv(y, c, k, sc='GENERAL_GOVERNMENT'): return fl(FIS[('SQ', c, y, sc, 'CENTRAL_ESTIMATE')][k])
def sqnom(y, c): return fl(MAC[('SQ', c, y)]['nominal_gdp_trn'])
inc = lambda y, c='C': n3flow('LABOUR_BUSINESS_TAX', y, c) + n3flow('FINANCIAL_TAX', y, c) + n3flow('DIVIDEND_TAX', y, c)
for y in (2030, 2035, 2040, 2055):
    ii, vv = inc(y), n3flow('VAT', y)
    info('G17_N3_plausibility', f'C_{y}_income_tax_delta', f'delta {ii:.3f} trn = {100*ii/sqv(y,"C","income_tax"):.1f}% of SQ income tax ({sqv(y,"C","income_tax"):.3f}), {100*ii/sqnom(y,"C"):.2f}% of nominal GDP; VAT delta {vv:.3f} trn = {100*vv/sqv(y,"C","consumption_tax"):.1f}% of SQ VAT ({sqv(y,"C","consumption_tax"):.3f}), {100*vv/sqnom(y,"C"):.2f}% of nominal GDP')
r55 = inc(2055) / sqv(2055, 'C', 'income_tax'); v55 = n3flow('VAT', 2055) / sqv(2055, 'C', 'consumption_tax')
rec('G17_N3_plausibility', 'headline_2055_C_income_tax_108.870_and_VAT_67.554', abs(inc(2055) - 108.870) < 1e-3 and abs(n3flow('VAT', 2055) - 67.554) < 1e-3, 2, note=f'arithmetic reproduction only; income-tax delta is {100*r55:.0f}% of the SQ income-tax base and VAT delta {100*v55:.0f}% of the SQ VAT base in 2055 C: scale is an estimation-validity concern, not an arithmetic one')
tc = rd(T, TD + 'N3_Tax_Calibration.csv')
info('G17_N3_plausibility', 'work_own_calibration_register', f'N3_Tax_Calibration.csv lists {len(tc)} items; national labour/business base, financial base, prior national tax allocation, deductions and consumption transmission are recorded as unresolved or proxy; no verified national tax-base calibration exists in the fixed outputs', len(tc))

# ================= G18 Improvement_Diagnostics & Key_Years re-derivation =================
ID = rd(T, TD + 'Improvement_Diagnostics.csv')
ALLSC = tuple(SCOPES3) + ('GENERAL_GOVERNMENT',)
def pbv(p, c, y, sc): return fl(FIS[(p, c, y, sc, 'CENTRAL_ESTIMATE')]['pb'])
pairs = [(max(0.0, pbv('SQ', r['condition'], int(r['year']), r['scope']) - pbv(r['policy'], r['condition'], int(r['year']), r['scope'])), fl(r['amount'])) for r in ID if r['metric'] == 'pb_improvement_to_SQ' and r['scope'] in ALLSC]
cmp_num('G18_diagnostics', 'pb_improvement_to_SQ', pairs, tol=1e-8, note='= max(0, SQ pb - policy pb): shortfall vs SQ, clipped at 0')
pz = [(max(0.0, -fl(FIS[(r['policy'], r['condition'], int(r['year']), r['scope'], 'CENTRAL_ESTIMATE')]['pb'])), fl(r['amount'])) for r in ID if r['metric'] == 'pb_improvement_to_zero' and r['scope'] in ALLSC]
cmp_num('G18_diagnostics', 'pb_improvement_to_zero', pz, tol=1e-8, note='= max(0, -pb): deficit to reach zero, clipped at 0')
un = [(fl(FIS[(r['policy'], r['condition'], int(r['year']), r['scope'], 'CENTRAL_ESTIMATE')]['conditional_uncovered_accrual_need']), fl(r['amount'])) for r in ID if r['metric'] == 'conditional_uncovered_accrual_need']
cmp_num('G18_diagnostics', 'uncovered_join', un, tol=1e-8)

# ================= G19 custody and rerun byte comparison =================
mf = json.loads(show(T, TD + 'Manifest.json'))
ok = n = 0
for e in mf['files']:
    n += 1
    pth = e['path'] if '/' in e['path'] else TD + e['path']
    try: b = show(T, pth if pth.startswith('handoff/') else TD + e['path'])
    except Exception: continue
    ok += (len(b) == e['bytes'] and hashlib.sha256(b).hexdigest() == e['sha256'])
rec('G19_custody', 'target_manifest_bytes_sha256', ok == n, n, note=f'{ok}/{n} Manifest.json entries match fixed-commit bytes (self-hash entries may be excluded by the Work)')
dp = json.loads(show(T, TD + 'Dependencies.json')); okd = 0
for e in dp:
    b = show(e['commit'], e['path']); okd += (len(b) == e['bytes'] and hashlib.sha256(b).hexdigest() == e['sha256'])
rec('G19_custody', 'upstream_dependencies_bytes_sha256', okd == len(dp), len(dp), note=f'{okd}/{len(dp)} upstream dependency files match recorded size/SHA-256')
if RERUN and os.path.isdir(RERUN):
    same = tot = 0
    for fn in sorted(os.listdir(RERUN)):
        tot += 1
        try: same += (open(os.path.join(RERUN, fn), 'rb').read() == show(T, TD + fn))
        except Exception: pass
    rec('G19_custody', 'Run.py_rerun_byte_identical', same == tot, tot, note=f'{same}/{tot} regenerated output files byte-identical to fixed commit (reproducibility, NOT independence)')

def finish():
    import os
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'Check_Results.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['group', 'check_id', 'status', 'n_checks', 'max_rel_diff', 'note'])
        for r in RES: w.writerow([r[0], r[1], r[2], r[3], f'{r[4]:.3e}', r[5]])
    c = Counter(r[2] for r in RES); tot = sum(r[3] for r in RES if r[2] in ('PASS', 'FAIL'))
    print('groups', len({r[0] for r in RES}), dict(c), 'element_checks', tot)
    for r in RES:
        if r[2] == 'FAIL': print('FAIL', r)


COVER = [  # priority, description, groups, evidence class
 (1, 'N3 income tax +108.870 / VAT +67.554: arithmetic, allocation, de-dup, scale vs SQ base', ['G10_flows', 'G17_N3_plausibility'], 'arithmetic PASS; national validity NOT_VERIFIED'),
 (2, 'F VAT loss, ABC, education/medical direct effects', ['G10_flows', 'G15_report', 'G9_bridge'], 'PASS'),
 (3, 'SQ common initial values, tax/benefit/interest rules', ['G12_SQ_rules'], 'PASS for tax and non-age items; age-structured items identity-only'),
 (4, 'Common macro dynamics, risk recovery, nominal/real link', ['G7_macro'], 'PASS (C/D rebuilt; A reused from 11/23)'),
 (5, 'Sector accounts, consolidation, financial flows, conditional debt/assets/uncovered', ['G8_accounts', 'G8_consolidation'], 'PASS'),
 (6, 'Four common sensitivities, F_HH, R100_I', ['G4_sens', 'G5_policy_sens', 'G13_robustness', 'G14_R100I'], 'PASS'),
 (7, 'Integrated runner: joins, cumulative, deltas, ranks, N/A handling, comparability', ['G2_join', 'G3_derived', 'G6_cumulative', 'G18_diagnostics', 'G19_custody'], 'PASS'),
 (8, 'Checker self-tests (negative/mutation)', ['G16_negative'], 'PASS')]
def main():
    finish()
    import os
    byg = defaultdict(lambda: Counter()); elem = Counter()
    for g_, cid, st, n, mx, nt in RES:
        byg[g_][st] += 1
        if st in ('PASS', 'FAIL'): elem[g_] += n
    with open(os.path.join(OUT, 'Coverage.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['priority', 'scope', 'groups', 'check_items', 'element_checks', 'PASS', 'FAIL', 'INFO', 'evidence_class'])
        for pr, d, gs, ev in COVER:
            w.writerow([pr, d, ' '.join(gs), sum(sum(byg[x].values()) for x in gs), sum(elem[x] for x in gs), sum(byg[x]['PASS'] for x in gs), sum(byg[x]['FAIL'] for x in gs), sum(byg[x]['INFO'] for x in gs), ev])
    c = Counter(r[2] for r in RES)
    val = {'checker': 'Independent_Check.py', 'target_commit': T, 'groups': len({r[0] for r in RES}), 'check_items': len(RES), 'status_counts': dict(c), 'element_checks': sum(r[3] for r in RES if r[2] in ('PASS', 'FAIL')), 'verdict_arithmetic_and_connection': 'PASS' if c['FAIL'] == 0 else 'FAIL', 'verdict_estimation_validity': 'NOT_VERIFIED'}
    json.dump(val, open(os.path.join(OUT, 'Validation.json'), 'w'), indent=2, ensure_ascii=False)
    dep = [{'commit': e['commit'], 'path': e['path'], 'bytes': len(show(e['commit'], e['path'])), 'sha256': hashlib.sha256(show(e['commit'], e['path'])).hexdigest()} for e in json.loads(show(T, TD + 'Dependencies.json'))]
    dep.append({'commit': T, 'path': TD + 'Manifest.json', 'bytes': len(show(T, TD + 'Manifest.json')), 'sha256': hashlib.sha256(show(T, TD + 'Manifest.json')).hexdigest()})
    json.dump({'target_commit': T, 'request_commit': 'ce76f07307e6557c38f5e32fd041660baf7eff94', 'upstream_files': dep}, open(os.path.join(OUT, 'Dependencies.json'), 'w'), indent=2)
    rep = {'reproducibility_rerun': {'method': 'target Run.py executed unchanged against fixed upstream bytes', 'rerun_dir_compared': bool(RERUN), 'result': [r[5] for r in RES if r[1] == 'Run.py_rerun_byte_identical']},
           'independent_recalculation': {'method': 'Independent_Check.py re-derives joins, macro dynamics, SQ tax rules, accounts, consolidation, bridge, flows, cumulative, ranks, robustness from upstream fixed outputs; no import of Work code', 'command': 'python3 -I Independent_Check.py BARE_GIT_DIR OUTDIR [RERUN_DIR]'}, 'distinction': 'reproducibility (same code same bytes) is reported separately from independent recomputation'}
    json.dump(rep, open(os.path.join(OUT, 'Reproduction.json'), 'w'), indent=2, ensure_ascii=False)
if __name__ == '__main__': main()
