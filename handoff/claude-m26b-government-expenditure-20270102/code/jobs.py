"""Build M-26b job files from the fixed baseline job lines."""
import re
from pathlib import Path

base = {}
for f in ('/home/claude/h37/work/jobs_D.txt', '/home/claude/h37/work/jobs_E.txt'):
    for line in Path(f).read_text().splitlines():
        if line.strip():
            tag, rest = line.split(' ', 1)
            base[tag] = rest
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
MAIN = 'SAIDX,CAPXFER,LAND'
VARIANTS = dict(LK=MAIN, S1='SAIDX', S2='CAPXFER', S3='LAND', D1=MAIN + ',EMPREL', D2='SAIDX,CAPXFER_NFC,LAND', OB='')


def line(prefix, case):
    env = base[case] + ' SPE_M25F_DIVBRACKET=1'
    if VARIANTS[prefix]:
        env += ' SPE_M26B_LINK=' + VARIANTS[prefix]
    return f'{prefix}_{case} {env}'


work = Path('/home/claude/m26b/work')
work.mkdir(exist_ok=True)
single = [f'DF_M05_{p}' for p in ('SQ', 'F', 'N3')]
(work / 'jobs_smoke.txt').write_text(line('LK', 'DF_M05_F') + '\n')
(work / 'jobs_main.txt').write_text('\n'.join([line('LK', c) for c in CASES if c != 'DF_M05_F']
                                             + [line('OB', 'DF_M05_SQ'), line('OB', 'DF_M05_F')]) + '\n')
(work / 'jobs_single.txt').write_text('\n'.join(line(v, c) for v in ('S1', 'S2', 'S3', 'D1', 'D2') for c in single) + '\n')
