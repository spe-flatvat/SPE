"""Job lines.  Base environment = a3338be8 settings/jobs/m1.txt (C_SQ, C_F2, C_N3), same as the previous study (61a3f00f)."""
from pathlib import Path
base = {}
for line in Path('/home/claude/h12/st4/jobs/m1.txt').read_text().splitlines():
    tag, policy, *env = line.split()
    if tag in ('C_SQ', 'C_F2', 'C_N3'):
        base[tag.split('_')[1][0] if tag != 'C_SQ' else 'SQ'] = (policy, dict(x.split('=', 1) for x in env))
SETS = dict(Z='SPE_AC_GROWTH=0', ONCE='SPE_INVEST_RETURN=ONCE', UNG='SPE_INVEST_RETURN=UNGATED',
            W1='SPE_WAGE_PRODUCTIVITY_ELAST=1.0', PRIOR='SPE_SCREEN_CASH=PRIOR',
            SUB='SPE_INVEST_SUBSTITUTION=0.199', SUBLO='SPE_INVEST_SUBSTITUTION=0.142', SUBHI='SPE_INVEST_SUBSTITUTION=0.251',
            LONG='SPE_CAPITAL_RELATIVE=LONG', SLACK='SPE_REVIEW_CAPACITY_SCALE=1.2',
            WS='SPE_WAGE_SCARCITY=0.3', PP='SPE_PRICE_PASS=0.5', T1='SPE_PRICE_PASS_INDEX=1.0', PS='SPE_PRICE_PASS=0.8', T0='SPE_PRICE_PASS_INDEX=0.0', WSH='SPE_WAGE_SCARCITY=1.0', ACC='SPE_WAGE_SCARCITY_DECAY=0', LINK='SPE_INVEST_WAGE=ON')
FILES = dict(p1=['P_SQ:SQ:2075:Z,PP', 'P_F:F:2075:Z,PP', 'P_N3:N:2075:Z,PP', 'PW_SQ:SQ:2075:Z,WS,PP', 'PWK_SQ:SQ:2075:Z,WS,LINK,PP', 'PO_SQ:SQ:2075:Z'],
             p2=['PWK_F:F:2075:Z,WS,LINK,PP', 'PWK_N3:N:2075:Z,WS,LINK,PP', 'PT1_SQ:SQ:2075:Z,WS,LINK,PP,T1', 'PS_SQ:SQ:2075:Z,WS,LINK,PS,T0', 'PM_SQ:SQ:2075:PP', 'PO_N3:N:2075:Z'],
             p3=['P30_SQ:SQ:2056:Z,PP', 'PW_F:F:2075:Z,WS,PP', 'PW_N3:N:2075:Z,WS,PP'])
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
    Path(f'/home/claude/h14/st6/jobs/{name}.txt').write_text('\n'.join(out) + '\n')
