"""Job files for M-26g.  R = research base after the M-26f owner ruling (SAIDX, consistent elasticity, target 0.35,
backlog 0.8, FINLIQ and INYEAR on; labour saving and wage OFF).  C = R + the two household real-income switches."""
from pathlib import Path

exec(Path('/home/claude/m26d/code/jobs.py').read_text().split('# smoke and regression')[0])
FL, IY = 'SPE_M26E_FINLIQ=ON', 'SPE_M26E_INYEAR=ON'
R = BASE + [BACKLOG, FL, IY]
TR, DH = 'SPE_M26G_TAXREAL=1', 'SPE_M26G_DEFLHIST=1'
C = R + [TR, DH]
SHOCK = dict(VT='SPE_M26G_VATPROBE=0.01', CS='SPE_M26G_COSTPROBE=0.02', WG='SPE_M26G_WAGEPROBE=0.02',
             DM=SHOCKS['D'], TF='SPE_M26A_TFP=0.01')
REPS = ['DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3']


def write(name, rows):
    (Path('/dev/shm/m26g/work') / name).write_text('\n'.join(rows) + '\n')
    print(name, len(rows))


write('jobs_smoke.txt', [line('R', 'DF_M05_SQ', R), line('C', 'DF_M05_SQ', C)])
main = [line('C', c, C) for c in CASES if c != 'DF_M05_SQ'] + [line('R', 'DF_ZERO_N3', R)]
write('jobs_main.txt', main)
rep = []
for c in REPS:
    rep += [line('Tr', c, R + [TR]), line('Dh', c, R + [DH]),
            line('Nb', c, R + ['SPE_HH_PRICE_RULE=NOMINAL_BUDGET']), line('Pa', c, R + ['SPE_HH_PRICE_RULE=PARTIAL_05']),
            line('Pk', c, R + [PRICE]), line('PkC', c, C + [PRICE])]
write('jobs_rep.txt', rep)
shock = []
for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
    for k, v in SHOCK.items():
        shock += [line('R' + k, c, R + [v]), line('C' + k, c, C + [v])]
    shock += [line('Cw', c, C + [WAGE])]
write('jobs_shock.txt', shock)
