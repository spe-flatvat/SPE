"""Policy comparison impact: formal originals vs the browser run, every numeric column of the two annual tables."""
import csv, io, json, subprocess
from pathlib import Path
index = list(csv.DictReader(open('inputs/Raw_Index.csv', encoding='utf-8-sig')))
def formal(case, name):
    [r] = [r for r in index if r['case'] == case and r['path'].split('/', 2)[2] == name]
    return subprocess.run(['/usr/bin/git', 'cat-file', 'blob', r['source_commit'] + ':' + r['source_path']], cwd='spe', capture_output=True, check=True).stdout.decode('utf-8-sig')
def num(v):
    try: x = float(v)
    except ValueError: return None
    return x if x == x and abs(x) != float('inf') else None
def load(text): return {int(float(r['year'])): r for r in csv.DictReader(io.StringIO(text))}
CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
summary = {}
for name in ('Kernel_ON_Annual.csv', 'Volume_Measure_Annual.csv'):
    A = {c: load(formal(c, name)) for c in CASES}
    B = {c: load((Path('browser') / c / 'files/runs' / ('X_' + c) / name).read_text(encoding='utf-8-sig')) for c in CASES}
    cols = [k for k in next(iter(A['ZERO_SQ'].values())) if k != 'year']
    pairs = flips = order = cells = over = 0; worst_cell = []; flip_list = []; text_diff = []
    for g in ('ZERO', 'M05'):
        for y in sorted(A[g + '_SQ']):
            for k in cols:
                a = {p: num(A[f'{g}_{p}'][y].get(k, '')) for p in ('SQ', 'F', 'N3')}
                b = {p: num(B[f'{g}_{p}'][y].get(k, '')) for p in ('SQ', 'F', 'N3')}
                for p in a:
                    if a[p] is None:
                        if A[f'{g}_{p}'][y].get(k) != B[f'{g}_{p}'][y].get(k): text_diff.append((g, p, y, k))
                        continue
                    cells += 1; d = abs(a[p] - b[p]); rel = d / max(1.0, abs(a[p]))
                    if rel > 1e-6: over += 1
                    worst_cell.append((rel, d, g, p, y, k, a[p], b[p]))
                if None in a.values() or None in b.values(): continue
                for p, q in (('F', 'SQ'), ('N3', 'SQ'), ('N3', 'F')):
                    ga, gb = a[p] - a[q], b[p] - b[q]; pairs += 1
                    sa = 0 if abs(ga) <= 1e-6 * max(1, abs(a[q])) else (1 if ga > 0 else -1)
                    sb = 0 if abs(gb) <= 1e-6 * max(1, abs(b[q])) else (1 if gb > 0 else -1)
                    if sa != sb: flips += 1; flip_list.append((g, p + '-' + q, y, k, ga, gb))
    worst_abs = max(worst_cell, key=lambda t: t[1])
    print('   max absolute', '%.3g' % worst_abs[1], worst_abs[2:6], '%.6g %.6g' % worst_abs[6:])
    worst_cell.sort(reverse=True, key=lambda t: t[0])
    summary[name] = dict(largest_absolute=dict(zip(('relative','absolute','growth','policy','year','column','formal','browser'), worst_abs)), columns=len(cols), numeric_cells=cells, cells_relative_gap_over_1e_6=over, text_cells_differ=len(text_diff),
        policy_pairs=pairs, pairs_whose_sign_changes=flips, sign_changes=flip_list[:50],
        largest=[dict(zip(('relative', 'absolute', 'growth', 'policy', 'year', 'column', 'formal', 'browser'), t)) for t in worst_cell[:10]])
    print(name, {k: v for k, v in summary[name].items() if k not in ('largest', 'sign_changes')})
    for t in worst_cell[:6]: print('   big', '%.2e %.3g' % (t[0], t[1]), t[2:6], '%.6g %.6g' % t[6:])
    for t in flip_list[:8]: print('   flip', t[:4], '%.3g %.3g' % t[4:])
    print('   text', text_diff[:5])
Path('work/impact.json').write_text(json.dumps(summary, indent=1) + '\n')
