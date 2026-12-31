"""Job lines.  Base = the previous integrated study (a3338be8, settings/jobs/m1.txt: C_SQ, C_F2, C_N3)."""
from pathlib import Path
base = {}
for line in Path('/home/claude/h12/st4/jobs/m1.txt').read_text().splitlines():
    tag, policy, *env = line.split()
    if tag in ('C_SQ', 'C_F2', 'C_N3'):
        base[tag.split('_')[1][0] if tag != 'C_SQ' else 'SQ'] = (policy, dict(x.split('=', 1) for x in env))
SETS = dict(Z='SPE_AC_GROWTH=0', ONCE='SPE_INVEST_RETURN=ONCE', UNG='SPE_INVEST_RETURN=UNGATED',
            W1='SPE_WAGE_PRODUCTIVITY_ELAST=1.0', PRIOR='SPE_SCREEN_CASH=PRIOR')
FILES = dict(m1=['G_SQ:SQ:2075:Z', 'G_N3:N:2075:Z', 'H_SQ:SQ:2075:Z,ONCE', 'H_N3:N:2075:Z,ONCE'],
             m2=['G_F:F:2075:Z', 'H_F:F:2075:Z,ONCE', 'O_SQ:SQ:2075:', 'J_SQ:SQ:2075:ONCE'],
             d1=['E_SHIFT:SQ:2075:Z,-SPE_SHIFT', 'E_WAGE:SQ:2075:Z,W1', 'E_UNG:SQ:2075:Z,UNG'],
             d2=['G30_SQ:SQ:2056:Z', 'H30_SQ:SQ:2056:Z,ONCE'],
             m3=['K_SQ:SQ:2075:Z,ONCE,PRIOR', 'K_N3:N:2075:Z,ONCE,PRIOR', 'K_F:F:2075:Z,ONCE,PRIOR', 'P_N3:N:2075:Z,PRIOR'],
             m4=['M_SQ:SQ:2075:ONCE,PRIOR', 'M_N3:N:2075:ONCE,PRIOR', 'M_F:F:2075:ONCE,PRIOR', 'O_N3:N:2075:Z'],
             d3=['K30_N3:N:2056:Z,ONCE,PRIOR', 'K30_SQ:SQ:2056:Z,ONCE,PRIOR'],
             d4=['E_UNG05:SQ:2075:UNG'], d5=['O2_N3:N:2075:'])
import sys
for name, specs in FILES.items():
    if sys.argv[1:] and name not in sys.argv[1:]:
        continue
    out = []
    for spec in specs:
        tag, key, end, extra = spec.split(':')
        policy, env = base[key]
        env = dict(env, END=end, SPE_RESEARCH_END=end)
        for item in filter(None, extra.split(',')):
            if item.startswith('-'):
                env.pop(item[1:]); continue
            k, v = SETS[item].split('=', 1)
            env[k] = v
        out.append(f"{tag} {policy} " + ' '.join(f'{k}={v}' for k, v in env.items()))
    Path(f'/home/claude/h13/st5/jobs/{name}.txt').write_text('\n'.join(out) + '\n')
