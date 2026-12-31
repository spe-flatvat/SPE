"""Write job lines.  python3 jobs.py <name> <end> TAG:POLICY[:ENV=V ...] ...   (base = previous integrated jobs)"""
import sys
from pathlib import Path
base = {}
for f, tags in (('m1', ('PI_SQ', 'PI_N3')), ('mf', ('PI_F2',))):
    for line in Path(f'/home/claude/h11/st3/jobs/{f}.txt').read_text().splitlines():
        tag, policy, *env = line.split()
        if tag in tags:
            base[tag.split('_')[1]] = (policy, env)
SETS = dict(B='SPE_BASE_ACCOUNT=SNA_FY2024', GOV='SPE_DIAG_GOV_SCALE=CAPACITY', EXP='SPE_DIAG_EXPORT_SCALE=CAPACITY',
            DW='SPE_DEMAND_INVESTMENT_WEIGHT=1', SP='SPE_STRUCT_PRICE=0.3', IM='SPE_IMPORT_ELAST=0.266',
            AC0='SPE_AC_GROWTH=0', WAGE='SPE_PW_WAGE=.5,.3,.1,.7', T='SPE_TARGET_CAPACITY=EX_DISRUPTION')
name, end, *specs = sys.argv[1:]
out = []
for spec in specs:
    tag, key, *extra = spec.split(':')
    policy, lines = base[key]
    env = dict(x.split('=', 1) for x in lines)
    env['END'] = end
    env['SPE_RESEARCH_END'] = str(max(2055, int(end)))
    for item in extra:
        if item.startswith('-'):
            env.pop(item[1:], None); continue
        for part in SETS.get(item, item).split():
            k, v = part.split('=', 1)
            env[k] = v
    out.append(f"{tag} {policy} " + ' '.join(f'{k}={v}' for k, v in env.items()))
Path(f'/home/claude/h12/st4/jobs/{name}.txt').write_text('\n'.join(out) + '\n')
