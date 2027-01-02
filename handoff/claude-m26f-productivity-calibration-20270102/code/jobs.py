"""Job files for M-26f.  R = research base after the M-26e owner ruling: SAIDX, consistent elasticity, target 0.35,
backlog 0.8, FINLIQ and INYEAR on, ATTRIB off.  C = R + labour saving with the two consistency switches."""
from pathlib import Path

exec(Path('/home/claude/m26d/code/jobs.py').read_text().split('# smoke and regression')[0])
FL, IY = 'SPE_M26E_FINLIQ=ON', 'SPE_M26E_INYEAR=ON'
R = BASE + [BACKLOG, FL, IY]
FIX_BOOK, FIX_BASE, LAG = 'SPE_M26F_LSBOOK=EFFECT', 'SPE_M26F_LSBASE=MARKET', 'SPE_M26F_LSLAG=1'
C = R + [SAVE, FIX_BOOK, FIX_BASE]
REPS = 'DF_M05_SQ'
REPN = 'DF_ZERO_N3'
DEMAND, LABOUR = SHOCKS['D'], SHOCKS['Lm']


def write(name, rows):
    (Path('/dev/shm/m26f/work') / name).write_text('\n'.join(rows) + '\n')
    print(name, len(rows))


write('jobs_smoke.txt', [line('R', REPS, R), line('OFFs', REPS, BASE + [SAVE])])
write('jobs_main.txt', [line('C', c, C) for c in CASES])
rep = []
for c in (REPS, REPN):
    rep += [line('Ls', c, R + [SAVE]), line('Lb', c, R + [SAVE, FIX_BOOK]), line('Lw', c, R + [SAVE, FIX_BASE]),
            line('Zn', c, C + [NOPROD]),
            line('Plo', c, C + ['SPE_M26D_PHIMAX=0.03']), line('Phi', c, C + ['SPE_M26D_PHIMAX=0.20']),
            line('Rlo', c, C + ['SPE_M26D_RHO=0.25']), line('Rhi', c, C + ['SPE_M26D_RHO=0.40']),
            line('Drob', c, C + ['SPE_M26D_DELTA_S=0.171']), line('Dsw', c, C + ['SPE_M26D_DELTA_S=0.330']),
            line('Dav', c, C + ['SPE_M26D_DELTA_S=0.271']), line('Lag', c, C + [LAG]),
            line('Rw', c, R + [WAGE]), line('Cw', c, C + [WAGE]),
            line('RD', c, R + [DEMAND]), line('CD', c, C + [DEMAND]),
            line('RL', c, R + [LABOUR]), line('CL', c, C + [LABOUR])]
write('jobs_rep.txt', rep)
