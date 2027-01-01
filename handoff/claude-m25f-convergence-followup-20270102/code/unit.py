"""1) the trigger condition applied to the recorded main-loop residuals of both environments;
2) the bracketing solver on synthetic flat-then-kink maps (no model run)."""
import csv, ast, sys
import numpy as np
csv.field_size_limit(10**9)
sys.path.insert(0, sys.argv[1])
from M25DivBracket import DividendBracket, START, WINDOW

def first_trigger(path, year='2038'):
    rows = [r for r in csv.DictReader(open(path)) if r['year'] == year and not r.get('phase')]
    s = DividendBracket(16, 1e-8)
    for r in rows:
        v = ast.literal_eval(r['residual_vector'])
        if s.step(int(r['iteration']), [1.0] * len(v), v) is not None:
            return int(r['iteration']), v[16]
    return None, None

for name, path in (('claude', sys.argv[2]), ('work', sys.argv[3])):
    print('trigger', name, '%s %.10g' % first_trigger(path))

def solve(eps, slope, kink, start, others_gain, tol=1e-8, limit=401):
    # unknown 1 is g: F(g) = g + eps - slope*max(0, g-kink); the other unknowns react to g and contract
    g = np.array([500., start, 3.])
    def F(x):
        return np.array([500. + others_gain * (x[1] - 1.) + .2 * (x[0] - 500.),
                         x[1] + eps - slope * max(0., x[1] - kink),
                         3. + .5 * (x[2] - 3.) + others_gain * (x[1] - 1.)])
    from Finance import FixedPointStep
    step, br = FixedPointStep(), DividendBracket(1, tol)
    x = g.copy()
    for i in range(1, limit):
        e = F(x) - x
        if np.max(np.abs(e)) <= tol:
            return i, float(x[1]), float(kink + eps / slope)
        n = br.step(i, x.tolist(), e.tolist())
        x = np.array(n) if n is not None else np.array(step.update(x.tolist(), e.tolist()) if i >= 65 else (x + .35 * e).tolist())
    return None, float(x[1]), float(kink + eps / slope)

ok = 0
cases = [(eps, slope, kink, start, gain) for eps in (1.5842e-5, 4.8e-6, 2e-8) for slope in (.3, 1., 1.6)
         for kink, start in ((1.1022, 1.0), (6.5075, 6.3), (1.1022, -0.5)) for gain in (0., .05)]
for c in cases:
    i, g, exact = solve(*c)
    good = i is not None and abs(g - exact) <= 1e-8 / c[1] + 1e-9
    ok += good
    if not good:
        print('FAIL', c, i, g, exact)
print('synthetic', ok, '/', len(cases))
# never active while the residual is falling
s = DividendBracket(0, 1e-8)
print('inactive on falling residual', all(s.step(i, [1.], [1e-2 * .9 ** i]) is None for i in range(1, 401)))
