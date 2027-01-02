"""Job files for the M-26b follow-up: SAIDX for the cases M-26b did not run with it alone, OFF regression, one re-run."""
from pathlib import Path

base = {}
for f in ('/home/claude/h37/work/jobs_D.txt', '/home/claude/h37/work/jobs_E.txt'):
    for line in Path(f).read_text().splitlines():
        if line.strip():
            tag, rest = line.split(' ', 1)
            base[tag] = rest
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
DONE = [f'DF_M05_{p}' for p in ('SQ', 'F', 'N3')]   # S1_ runs delivered by M-26b are reused


def line(prefix, case, link):
    env = base[case] + ' SPE_M25F_DIVBRACKET=1'
    if link:
        env += ' SPE_M26B_LINK=' + link
    return f'{prefix}_{case} {env}'


work = Path('/home/claude/m26bf/work')
(work / 'jobs_saidx.txt').write_text('\n'.join(line('S1', c, 'SAIDX') for c in CASES if c not in DONE) + '\n')
(work / 'jobs_check.txt').write_text('\n'.join([line('OB', 'DF_M05_SQ', ''), line('OB', 'DFC_ZERO_N3', ''),
                                              line('S1', 'DF_M05_SQ', 'SAIDX')]) + '\n')

single = [f'DF_M05_{p}' for p in ('SQ', 'F', 'N3')]


def net(prefix, case, link):
    return line(prefix, case, link) + ' SPE_M26BF_NETCUR=1'


(work / 'jobs_net.txt').write_text('\n'.join([net('N1', c, '') for c in single]
                                             + [net('J', c, 'SAIDX') for c in CASES]
                                             + [line('OC', 'DF_M05_F', '')]) + '\n')
