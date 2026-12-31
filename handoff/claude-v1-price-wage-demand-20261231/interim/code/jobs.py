"""Write job lines.  python3 jobs.py <name> <end> TAG:POLICY[:ENV=V ...] ..."""
import sys, re
from pathlib import Path
base = {}
for line in Path('/home/claude/h8/st/jobs/main.txt').read_text().splitlines():
    tag, policy, *env = line.split()
    base[tag.split('_')[1]] = env
SETS = dict(
    WAGE='SPE_PW_WAGE=.5,.3,.1,.7',
    WEALTH='SPE_PW_WEALTH=.02',
    RATE='SPE_PW_RATE_C=.25 SPE_PW_RATE_I=1.5',
    RULE='SPE_PW_RULE=1.5',
)
SETS['PW'] = SETS['WAGE'] + ' ' + SETS['WEALTH']
SETS['PWR'] = SETS['PW'] + ' ' + SETS['RATE'] + ' ' + SETS['RULE']
name, end, *specs = sys.argv[1:]
out = []
for spec in specs:
    tag, policy, *extra = spec.split(':')
    env = dict(x.split('=', 1) for x in base[policy])
    env['END'] = end
    env['SPE_RESEARCH_END'] = str(max(2055, int(end)))
    for item in extra:
        for part in SETS.get(item, item).split():
            k, v = part.split('=', 1)
            env[k] = v.replace('@', ':')
    out.append(f"{tag} {policy} " + ' '.join(f'{k}={v}' for k, v in env.items()))
Path(f'/home/claude/h9/st/jobs/{name}.txt').write_text('\n'.join(out) + '\n')
