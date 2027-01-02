#!/usr/bin/env python3
"""decompose.py <prior> <out>: LMDI decomposition of real GDP for the 12 R and 12 P fixed originals (no model run).

Production (M-25e, unchanged in R and P):
  capacity = 580 * D * [ (1-s) * A^(1/(1-s)) * L^(0.65/(1-s)) * k^((0.35-s)/(1-s)) + s * H/H0 ]
  s = imputed-rent share of 2027 (fixed)
  k = (B+N+G opening stock - this year's damage) / (same at 2027), H = dwellings net of this year's damage
  real GDP (constant price) = capacity * utilisation
Log changes are split exactly with logarithmic means.  The residual is
reported, and the capacity rebuilt from the formula is checked against the saved capacity."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
PRIOR, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
YEARS = list(range(2027, 2056))
PARTS = [
    ('tech', '外生非労働技術'), ('labour_demography', '労働（人口・就業：外生）'), ('labour_demand', '労働（需要弱さによる調整）'),
    ('cap_private_inv', '生産資本：民間の納入投資'), ('cap_public_inv', '生産資本：政府の納入投資'), ('cap_repair', '生産資本：復旧'),
    ('cap_depreciation', '生産資本：減耗'), ('cap_writeoff', '生産資本：災害等の除却'), ('cap_damage_year', '生産資本：当年の使用不能'),
    ('housing', '住宅ストック（帰属家賃）'), ('disruption', '災害等の当年係数'),
    ('utilisation', '稼働・需要・供給配分（GDP/供給能力）')]


def L(a, b):
    return a if abs(a - b) <= 1e-12 * max(abs(a), abs(b)) else (a - b) / math.log(a / b)


def read(g, c, name):
    return {int(r['year']): r for r in csv.DictReader(open(PRIOR / g / c / (name + '.csv')))}


def state(g, c):
    k, v = read(g, c, 'Kernel_ON_Annual'), read(g, c, 'Volume_Measure_Annual')
    res = {}
    f = lambda y, n: float(k[y][n])
    kp0 = h0 = s0 = None
    for y in YEARS:
        if s0 is None:
            s0 = f(y, 'm25e_rent_share')  # production uses the opening share, fixed for all years
        s = s0
        opening = {a: f(y, 'm25e_%s_open' % a) for a in 'BNGH'}
        damage = {a: f(y, 'm25e_%s_damage' % a) for a in 'BNGH'}
        kp_open = math.fsum(opening[a] for a in 'BNG')
        kp_eff = kp_open - math.fsum(damage[a] for a in 'BNG')
        h_eff = opening['H'] - damage['H']
        if kp0 is None:
            kp0, h0 = kp_open, opening['H']
        A, Li, skill, D = f(y, 'b10_technology'), f(y, 'b10_labor_index'), f(y, 'b10_skill_factor'), f(y, 'b10_disruption')
        e, beta, alpha = 1 / (1 - s), 0.65 / (1 - s), (0.35 - s) / (1 - s)
        M = (1 - s) * A ** e * Li ** beta * (kp_eff / kp0) ** alpha
        h = s * h_eff / h0
        cap = f(y, 'capacity')
        err = abs(580 * D * (M + h) / cap - 1)
        Y = float(v[y]['real_gdp_constant_price'])
        flows = {n: {a: f(y, 'm25e_%s_%s' % (a, n)) for a in 'BNG'} for n in ('invest', 'repair', 'dep', 'close')}
        res[y] = dict(s=s, A=A, Li=Li, skill=skill, D=D, e=e, beta=beta, alpha=alpha, M=M, h=h, x=h_eff / h0, Q=M + h,
                      cap=cap, Y=Y, U=Y / cap, kp_open=kp_open, kp_eff=kp_eff, kp0=kp0, err=err,
                      roll=abs(math.fsum(opening[a] + flows['invest'][a] + flows['repair'][a] - flows['dep'][a] - damage[a]
                                         - flows['close'][a] for a in 'BNG')),
                      inv_private=flows['invest']['B'] + flows['invest']['N'], inv_public=flows['invest']['G'],
                      repair=math.fsum(flows['repair'].values()), dep=math.fsum(flows['dep'].values()),
                      writeoff=math.fsum(damage[a] for a in 'BNG'))
    return res


def step(a, b):
    """Contributions to ln Y(b) - ln Y(a); b is the year after a."""
    mid = lambda n: (a[n] + b[n]) / 2
    wM = L(b['M'], a['M']) / L(b['Q'], a['Q'])
    lnk = lambda z: math.log(z['kp_eff'] / z['kp0'])
    out = dict.fromkeys([p for p, _ in PARTS], 0.0)
    out['tech'] = wM * mid('e') * math.log(b['A'] / a['A'])
    out['labour_demography'] = wM * mid('beta') * (math.log(b['Li'] / b['skill']) - math.log(a['Li'] / a['skill']))
    out['labour_demand'] = wM * mid('beta') * math.log(b['skill'] / a['skill'])
    cap = wM * mid('alpha')
    open_change = cap * math.log(b['kp_open'] / a['kp_open'])
    flows = dict(cap_private_inv=a['inv_private'], cap_public_inv=a['inv_public'], cap_repair=a['repair'],
                 cap_depreciation=-a['dep'], cap_writeoff=-a['writeoff'])
    total = math.fsum(flows.values())
    assert abs(total - (b['kp_open'] - a['kp_open'])) < 1e-6, (total, b['kp_open'] - a['kp_open'])
    for n, x in flows.items():
        out[n] = cap * x / L(b['kp_open'], a['kp_open'])
    out['cap_damage_year'] = cap * (math.log(b['kp_eff'] / b['kp_open']) - math.log(a['kp_eff'] / a['kp_open']))
    out['housing'] = mid('s') * (b['x'] - a['x']) / L(b['Q'], a['Q'])
    out['disruption'] = math.log(b['D'] / a['D'])
    out['utilisation'] = math.log(b['U'] / a['U'])
    residual = math.log(b['Y'] / a['Y']) - math.fsum(out.values()) - (open_change - math.fsum(out[n] for n in flows))
    return out, residual


def write(name, rows):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


label = dict(PARTS)
S = {(g, c): state(g, c) for g in ('r', 'p') for c in CASES}
annual, period, worst = [], {}, dict(capacity_formula=0.0, capital_roll=0.0, residual=0.0)
for (g, c), s in S.items():
    worst['capacity_formula'] = max(worst['capacity_formula'], max(z['err'] for z in s.values()))
    worst['capital_roll'] = max(worst['capital_roll'], max(z['roll'] for z in s.values()))
    total = dict.fromkeys(label, 0.0)
    res_total = 0.0
    for y in YEARS[1:]:
        out, res = step(s[y - 1], s[y])
        worst['residual'] = max(worst['residual'], abs(res))
        res_total += res
        for n in label:
            total[n] += out[n]
        annual.append(dict(generation=g, case=c, year=y, real_gdp=s[y]['Y'], capacity=s[y]['cap'],
                           gdp_change_log_pct=100 * math.log(s[y]['Y'] / s[y - 1]['Y']),
                           **{n: 100 * out[n] for n in label}, residual=100 * res))
    period[g, c] = dict(total=total, residual=res_total, y27=s[2027]['Y'], y55=s[2055]['Y'])
assert worst['capacity_formula'] < 1e-10 and worst['residual'] < 1e-10, worst
write('Annual_Contributions.csv', annual)

rows = []
for (g, c), p in period.items():
    dlog = math.log(p['y55'] / p['y27'])
    scale = (p['y55'] - p['y27']) / dlog
    for n in list(label) + ['residual']:
        x = p['residual'] if n == 'residual' else p['total'][n]
        rows.append(dict(generation=g, case=c, component=n, label=label.get(n, '残差'), log_points=100 * x,
                         trillion_yen=scale * x, pct_per_year=100 * x / 28))
    rows.append(dict(generation=g, case=c, component='total', label='合計（2027→2055の実質GDP変化）', log_points=100 * dlog,
                     trillion_yen=p['y55'] - p['y27'], pct_per_year=100 * dlog / 28))
write('Period_Contributions.csv', rows)


def gap(a, b, kind, name):
    """ln Y_a(2055) - ln Y_b(2055) = gap in 2027 + difference of the accumulated contributions."""
    pa, pb = period[a], period[b]
    d = math.log(pa['y55'] / pb['y55'])
    scale = (pa['y55'] - pb['y55']) / d if abs(d) > 1e-12 else pb['y55']
    parts = {n: pa['total'][n] - pb['total'][n] for n in label}
    parts['gap_2027'] = math.log(pa['y27'] / pb['y27'])
    parts['residual'] = pa['residual'] - pb['residual']
    return [dict(comparison=kind, pair=name, component=n, label=label.get(n, {'gap_2027': '2027年度の水準差', 'residual': '残差'}.get(n)),
                 log_points=100 * x, trillion_yen=scale * x) for n, x in parts.items()] + [
        dict(comparison=kind, pair=name, component='total', label='合計（2055年度の実質GDP差）', log_points=100 * d,
             trillion_yen=pa['y55'] - pb['y55'])]


rows = []
for g in ('r', 'p'):
    for base in ('DF_M05', 'DF_ZERO', 'DFC_M05', 'DFC_ZERO'):
        for pol in ('F', 'N3'):
            rows += gap((g, base + '_' + pol), (g, base + '_SQ'), 'policy_minus_SQ', '%s %s_%s-SQ' % (g, base, pol))
for c in CASES:
    rows += gap(('p', c), ('r', c), 'P_minus_R', 'P-R ' + c)
for g in ('r', 'p'):
    for risk in ('DF', 'DFC'):
        for pol in ('SQ', 'F', 'N3'):
            rows += gap((g, '%s_ZERO_%s' % (risk, pol)), (g, '%s_M05_%s' % (risk, pol)), 'ZERO_minus_M05',
                        '%s %s_%s' % (g, risk, pol))
write('Gap_Decomposition.csv', rows)
print('series', len(S), 'annual rows', len(annual), 'worst', worst)
for g in ('r', 'p'):
    for c in ('DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3'):
        p = period[g, c]
        t = p['total']
        cap = sum(t[n] for n in t if n.startswith('cap_'))
        print(g, c, 'GDP %.1f->%.1f' % (p['y27'], p['y55']), 'dln %.1f' % (100 * math.log(p['y55'] / p['y27'])),
              ' '.join('%s %.1f' % (n, 100 * x) for n, x in (('tech', t['tech']), ('labour', t['labour_demography'] + t['labour_demand']),
              ('capital', cap), ('housing', t['housing']), ('disrupt', t['disruption']), ('util', t['utilisation']))))
