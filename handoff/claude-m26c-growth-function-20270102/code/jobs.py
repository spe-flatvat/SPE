"""Job files for M-26c (smoke, regression, 12-case candidate, single switches, sensitivity, shock pairs)."""
from pathlib import Path

base = {}
for f in ('/home/claude/h37/work/jobs_D.txt', '/home/claude/h37/work/jobs_E.txt'):
    for line in Path(f).read_text().splitlines():
        if line.strip():
            tag, rest = line.split(' ', 1)
            base[tag] = rest
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
SAIDX = 'SPE_M26B_LINK=SAIDX'
EXPECT, TARGET, ALPHA = 'SPE_M26C_EXPECT=1', 'SPE_M26C_TARGET=0.35', 'SPE_M26A_TARGET_ALPHA=1'
CAND = [SAIDX, EXPECT, TARGET, ALPHA]
SHOCKS = dict(D='SPE_REAL_INCOME_PROBE=5 SPE_M26C_PROBE_YEAR=2030 SPE_M26C_PROBE_PERSIST=1',
              T='SPE_M26A_TFP=0.01', L='SPE_M26C_LAB=0.01', I='SPE_M26A_ORDER=5')
BIG = dict(D=SHOCKS['D'].replace('PROBE=5 ', 'PROBE=10 '), T='SPE_M26A_TFP=0.02')
REP = ['DF_M05_SQ', 'DF_ZERO_N3']


def line(prefix, case, extra):
    return ' '.join([f'{prefix}_{case}', base[case], 'SPE_M25F_DIVBRACKET=1', *extra])


def write(name, rows):
    (Path('/home/claude/m26c/work') / name).write_text('\n'.join(rows) + '\n')
    print(name, len(rows))


write('jobs_smoke.txt', [line('OB', 'DF_M05_SQ', []), line('C', 'DF_M05_SQ', CAND),
                         line('PCD', 'DF_M05_SQ', CAND + [SHOCKS['D']]), line('PCL', 'DF_ZERO_N3', CAND + [SHOCKS['L']])])
write('jobs_main.txt', [line('OB', 'DFC_ZERO_N3', []), line('OS', 'DF_M05_F', [SAIDX]), line('OS', 'DF_ZERO_N3', [SAIDX])]
      + [line('C', c, CAND) for c in CASES if c != 'DF_M05_SQ'])
single = []
for c in ('DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3'):
    single += [line('E', c, [SAIDX, EXPECT]), line('T', c, [SAIDX, TARGET]), line('A', c, [SAIDX, ALPHA])]
for c in ('DF_M05_SQ', 'DF_M05_N3'):
    single += [line('K0', c, [SAIDX, EXPECT, ALPHA]),
               line('K1', c, [SAIDX, EXPECT, 'SPE_M26C_TARGET=1.0', ALPHA])]
write('jobs_single.txt', single)
shock = []
for c in REP:
    for k in ('D', 'T', 'L', 'I', 'DT', 'DL', 'TL', 'TI', 'LI', 'DI'):
        for cfg, env in (('B', [SAIDX]), ('C', CAND)):
            name = f'P{cfg}{k}'
            if (name, c) in (('PCD', 'DF_M05_SQ'), ('PCL', 'DF_ZERO_N3')):
                continue     # run in the smoke file
            shock.append(line(name, c, env + [SHOCKS[x] for x in k]))
    shock += [line('PCD2', c, CAND + [BIG['D']]), line('PCT2', c, CAND + [BIG['T']]),
              line('PCD2T2', c, CAND + [BIG['D'], BIG['T']])]
write('jobs_shock.txt', shock)
