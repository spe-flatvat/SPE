"""Job files for M-26e.  R = M-26d research base (SAIDX, consistent elasticity, target 0.35, backlog 0.8);
N = R + the three M-26e switches (new candidate).  A later assignment of the same variable wins."""
from pathlib import Path

exec(Path('/home/claude/m26d/code/jobs.py').read_text().split('# smoke and regression')[0])
R = BASE + [BACKLOG]
FL, IY, AT = 'SPE_M26E_FINLIQ=ON', 'SPE_M26E_INYEAR=ON', 'SPE_M26E_ATTRIB=ON'
NEW = [FL, IY, AT]


def write(name, rows):
    (Path('/home/claude/m26e/work') / name).write_text('\n'.join(rows) + '\n')
    print(name, len(rows))


write('jobs_smoke.txt', [line('OFF', 'DF_M05_SQ', R), line('N', 'DF_M05_SQ', R + NEW)])

CASES8 = [c for c in CASES if c not in REP]
write('jobs_main.txt', [line('R', c, R) for c in CASES if c not in REP] + [line('N', c, R + NEW) for c in CASES if c != 'DF_M05_SQ'])
rest = []
for c in REP:
    rest += [line('Fl', c, R + [FL]), line('Iy', c, R + [IY]), line('At', c, R + [AT]), line('CN', c, BASE + ALL + NEW)]
IN, EX = 'SPE_M26A_OWNCASH_INYEAR=0.4', 'SPE_M26A_OWNCASH=0.4'
for c in ('DF_M05_SQ', 'DF_M05_N3'):
    rest += [line('SIr', c, R + [IN]), line('SIn', c, R + NEW + [IN]),
             line('SIh', c, R + NEW + [IN, 'SPE_M26A_CREDIT=0.5']), line('SIz', c, R + NEW + [IN, 'SPE_M26A_CREDIT=0']),
             line('SEr', c, R + [EX]), line('SEn', c, R + NEW + [EX]),
             line('Kp', c, R + NEW + ['SPE_M26E_FINCAP=0.0002']), line('Kz', c, R + NEW + ['SPE_M26E_FINCAP=0'])]
write('jobs_rest.txt', rest)
write('jobs_off.txt', [line('OFF', 'DF_M05_N3', BASE + ALL)])
