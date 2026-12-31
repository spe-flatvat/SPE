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
XD = 'SPE_XD_WORLD=/home/claude/h11/st3/inputs/World_Growth_GS2022.csv'
SETS['X0'] = XD + ' SPE_XD_SHARE=0 SPE_FX_PPP=.5'
SETS['X1'] = XD + ' SPE_XD_SHARE=-.01 SPE_FX_PPP=.5'
SETS['X2'] = XD + ' SPE_XD_SHARE=-.02 SPE_FX_PPP=.5'
SETS['X1NF'] = XD + ' SPE_XD_SHARE=-.01'
SETS['G0'] = 'SPE_PUBCAP=ON SPE_PUBCAP_EPS=0'
SETS['G5'] = 'SPE_PUBCAP=ON SPE_PUBCAP_EPS=.5'
SETS['WORK'] = 'SPE_STRUCT_PRICE=0.08 SPE_STRUCT_EXPORT_ELAST=0.198561 SPE_IMPORT_ELAST=0.266'
SETS['P'] = 'SPE_CAPITAL_PRICE=COMMON_RELATIVE'
SETS['A'] = 'SPE_ALIGN_APC=MARKET'
SETS['M'] = 'SPE_ALIGN_IMPORT=APPLIED_BASE'
SETS['I'] = SETS['A'] + ' ' + SETS['M']
name, end, *specs = sys.argv[1:]
out = []
for spec in specs:
    tag, policy, *extra = spec.split(':')
    env = dict(x.split('=', 1) for x in base[policy])
    env['END'] = end
    env['SPE_RESEARCH_END'] = str(max(2055, int(end)))
    for item in extra:
        if item.startswith('-'):
            env.pop(item[1:], None); continue
        for part in SETS.get(item, item).split():
            k, v = part.split('=', 1)
            env[k] = v.replace('@', ':')
    out.append(f"{tag} {policy} " + ' '.join(f'{k}={v}' for k, v in env.items()))
Path(f'/home/claude/h11/st3/jobs/{name}.txt').write_text('\n'.join(out) + '\n')
