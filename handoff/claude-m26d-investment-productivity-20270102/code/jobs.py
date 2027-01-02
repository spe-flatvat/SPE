"""Job files for M-26d.  BASE = research baseline after the M-26c owner ruling; M26D switches are added to it."""
from pathlib import Path

base = {}
for f in ('/home/claude/h37/work/jobs_D.txt', '/home/claude/h37/work/jobs_E.txt'):
    for line in Path(f).read_text().splitlines():
        if line.strip():
            tag, rest = line.split(' ', 1)
            base[tag] = rest
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
SAIDX = 'SPE_M26B_LINK=SAIDX'
BASE = [SAIDX, 'SPE_M26C_TARGET=0.35', 'SPE_M26A_TARGET_ALPHA=1']
M26C_CAND = [SAIDX, 'SPE_M26C_EXPECT=1', 'SPE_M26C_TARGET=0.35', 'SPE_M26A_TARGET_ALPHA=1']
BACKLOG, WAGE, SAVE = 'SPE_M26D_BACKLOG=0.8', 'SPE_M26D_WAGE=0.15', 'SPE_M26D_LABORSAVE=0.5'
NOPROD, PRICE = 'SPE_M26D_LSPROD=OFF', 'SPE_STRUCT_PRICE=0.26'
ALL = [BACKLOG, WAGE, SAVE]
REP = ['DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3']
SHOCKS = dict(D='SPE_REAL_INCOME_PROBE=5 SPE_M26C_PROBE_YEAR=2030 SPE_M26C_PROBE_PERSIST=1',
              T='SPE_M26A_TFP=0.01', L='SPE_M26C_LAB=0.01', Lm='SPE_M26C_LAB=-0.02', I='SPE_M26A_ORDER=5')


def line(prefix, case, extra):
    # a later assignment of the same variable wins (used by the price sensitivity)
    env = dict(x.split('=', 1) for x in base[case].split()[1:])
    for item in ['SPE_M25F_DIVBRACKET=1', *extra]:
        for x in item.split():
            k, v = x.split('=', 1)
            env[k] = v
    return ' '.join([f'{prefix}_{case}', base[case].split()[0], *(f'{k}={v}' for k, v in env.items())])


def write(name, rows):
    (Path('/home/claude/m26d/work') / name).write_text('\n'.join(rows) + '\n')
    print(name, len(rows))


# smoke and regression (switches of this round unset must reproduce fixed originals)
write('jobs_smoke.txt', [line('OB', 'DF_M05_SQ', []), line('OC', 'DF_M05_SQ', M26C_CAND),
                         line('B', 'DF_M05_SQ', BASE), line('C', 'DF_M05_SQ', BASE + ALL)])
main = [line('OB', 'DFC_ZERO_N3', []), line('OC', 'DF_ZERO_N3', M26C_CAND)]
main += [line('B', c, BASE) for c in CASES if c != 'DF_M05_SQ']
main += [line('C', c, BASE + ALL) for c in CASES if c != 'DF_M05_SQ']
write('jobs_main.txt', main)
single = []
for c in REP:
    single += [line('Sb', c, BASE + [BACKLOG]), line('Sw', c, BASE + [WAGE]), line('Ss', c, BASE + [SAVE]),
               line('Sn', c, BASE + [SAVE, NOPROD]), line('Sp', c, BASE + [PRICE]),
               line('Cp', c, BASE + ALL + [PRICE])]
write('jobs_single.txt', single)
sens = []
for c in ('DF_M05_SQ', 'DF_M05_N3'):
    sens += [line('b05', c, BASE + ['SPE_M26D_BACKLOG=0.5']), line('b10', c, BASE + ['SPE_M26D_BACKLOG=1.0']),
             line('w09', c, BASE + ['SPE_M26D_WAGE=0.092']), line('w33', c, BASE + ['SPE_M26D_WAGE=0.33']),
             line('t025', c, BASE + ['SPE_M26D_LABORSAVE=0.25']), line('t10', c, BASE + ['SPE_M26D_LABORSAVE=1.0']),
             line('r025', c, BASE + [SAVE, 'SPE_M26D_RHO=0.25']), line('r040', c, BASE + [SAVE, 'SPE_M26D_RHO=0.40']),
             line('h05', c, BASE + [SAVE, 'SPE_M26D_PHIMAX=0.05']), line('h20', c, BASE + [SAVE, 'SPE_M26D_PHIMAX=0.20']),
             line('d10', c, BASE + [SAVE, 'SPE_M26D_DELTA_S=0.10']), line('d315', c, BASE + [SAVE, 'SPE_M26D_DELTA_S=0.315']),
             line('k0', c, [SAIDX, 'SPE_M26A_TARGET_ALPHA=1', *ALL]),
             line('k10', c, [SAIDX, 'SPE_M26C_TARGET=1.0', 'SPE_M26A_TARGET_ALPHA=1', *ALL])]
write('jobs_sens.txt', sens)
shock = []
for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
    for k in ('D', 'T', 'L', 'Lm', 'I', 'DL'):
        extra = [SHOCKS['D'], SHOCKS['L']] if k == 'DL' else [SHOCKS[k]]
        shock += [line('PB' + k, c, BASE + extra), line('PC' + k, c, BASE + ALL + extra)]
write('jobs_shock.txt', shock)
