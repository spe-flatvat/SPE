import csv, json
from pathlib import Path
annual = list(csv.DictReader(open('inputs/Annual.csv', encoding='utf-8-sig')))
out = []
for g, gv in (('ZERO', 0.0), ('M05', -0.005)):
    ref, got = {}, {}
    for p in ('SQ', 'F', 'N3'):
        ref[p] = {int(r['year']): (float(r['real_gdp']), float(r['household_income_real'])) for r in annual if r['policy'] == p and abs(float(r['growth']) - gv) < 1e-12}
        got[p] = {x['year']: (float(x['real']), float(x['disposable'])) for x in json.loads(Path(f'browser/{g}_{p}/result.json').read_text())['result']['rows']}
    for i, metric in enumerate(('real_gdp', 'household_income_real')):
        for p in ('F', 'N3'):
            gf = {y: ref[p][y][i] - ref['SQ'][y][i] for y in ref['SQ']}
            gb = {y: got[p][y][i] - got['SQ'][y][i] for y in ref['SQ']}
            moved = max(abs(gf[y] - gb[y]) for y in gf)
            nonzero = [abs(v) for v in gf.values() if abs(v) > 1e-6]
            out.append(dict(growth=g, metric=metric, pair=p + '-SQ', cumulative_formal=sum(gf.values()), cumulative_browser=sum(gb.values()),
                            y2055_formal=gf[2055], y2055_browser=gb[2055], max_shift=moved, smallest_nonzero_gap=min(nonzero),
                            sign_changes=sum((gf[y] > 1e-6) != (gb[y] > 1e-6) or (gf[y] < -1e-6) != (gb[y] < -1e-6) for y in gf)))
            o = out[-1]; print(g, metric[:9], o['pair'], 'cum %.4f/%.4f 2055 %.4f/%.4f shift %.2e min_gap %.3g flips %d' % (o['cumulative_formal'], o['cumulative_browser'], o['y2055_formal'], o['y2055_browser'], o['max_shift'], o['smallest_nonzero_gap'], o['sign_changes']))
    rank = lambda t, y, i: tuple(sorted(t, key=lambda p: -t[p][y][i]))
    print(g, 'years whose 3-policy order differs', [sum(rank(ref, y, i) != rank(got, y, i) for y in ref['SQ']) for i in (0, 1)])
Path('work/headline.json').write_text(json.dumps(out, indent=1) + '\n')
d = json.loads(Path('work/impact.json').read_text())
