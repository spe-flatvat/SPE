"""Job files for M-26h.  R = research base after the M-26g owner ruling (same as the M-26g R; the household switches stay OFF).
C = R + TAXREAL + DEFLHIST (comparison candidate of M-26g).  K = R + price coefficient 0.26, CK = C + 0.26.
Runs already delivered with identical settings (M-26g: C_, Pk_, PkC_, C-shocks; M-26e: N_ = R) are reused, not rerun."""
from pathlib import Path

exec(Path('/home/claude/m26d/code/jobs.py').read_text().split('# smoke and regression')[0])
FL, IY = 'SPE_M26E_FINLIQ=ON', 'SPE_M26E_INYEAR=ON'
R = BASE + [BACKLOG, FL, IY]
TR, DH = 'SPE_M26G_TAXREAL=1', 'SPE_M26G_DEFLHIST=1'
C = R + [TR, DH]
K26 = 'SPE_STRUCT_PRICE=0.26'
K, CK = R + [K26], C + [K26]
SL = 'SPE_M26H_SLACK=0.26'
WE = 'SPE_M26H_WAGEEXP=1'
SHOCK = dict(VT='SPE_M26G_VATPROBE=0.01', CS='SPE_M26G_COSTPROBE=0.02', WG='SPE_M26G_WAGEPROBE=0.02',
             DM=SHOCKS['D'], TF='SPE_M26A_TFP=0.01')
REPS = ['DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3']
OUT = Path('/dev/shm/m26h/work')


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text('\n'.join(rows) + '\n')
    print(name, len(rows))


def unset(text, name):
    return ' '.join(x for x in text.split() if not x.startswith(name + '='))


write('jobs_smoke.txt', [line('OFF', 'DF_M05_SQ', C), line('OFF', 'DF_ZERO_N3', R)])
write('jobs_main.txt', [line('K', c, K) for c in CASES if c not in REPS] + [line('CK', c, CK) for c in CASES if c not in REPS]
      + [line('CKSL', c, CK + [SL]) for c in CASES])
rep = []
for c in REPS:
    rep += [line('K04', c, R + ['SPE_STRUCT_PRICE=0.04']), line('K17', c, R + ['SPE_STRUCT_PRICE=0.17']),
            line('K35', c, R + ['SPE_STRUCT_PRICE=0.35']),
            line('CWE', c, C + [WE]), line('CKWE', c, CK + [WE]),
            unset(line('CKGn', c, CK), 'SPE_STRUCT_ALLOC'), line('CKGa', c, CK + ['SPE_STRUCT_ALLOC=SYMMETRIC_ALL']),
            unset(line('CKXp', c, CK), 'SPE_EXPORT_SUPPLY'),
            line('CKB0', c, CK + ['SPE_M26D_BACKLOG=0']), line('CKEx', c, CK + ['SPE_M26C_EXPECT=1'])]
write('jobs_rep.txt', rep)
write('jobs_shock.txt', [line('CK' + k, c, CK + [v]) for c in ('DF_M05_SQ', 'DF_ZERO_N3') for k, v in SHOCK.items()])
