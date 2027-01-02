"""Pairs of the three switches on the representative cases (for the factorial decomposition) and the no-guard run."""
exec(open(__file__.rsplit('/', 1)[0] + '/jobs.py').read().split('# smoke and regression')[0])
rows = []
for c in REP:
    rows += [line('Pbw', c, BASE + [BACKLOG, WAGE]), line('Pbs', c, BASE + [BACKLOG, SAVE]),
             line('Pws', c, BASE + [WAGE, SAVE])]
rows += [line('Cn', c, BASE + ALL + ['SPE_M26D_WAGE_PROFIT=OFF']) for c in ('DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3')]
write('jobs_pairs.txt', rows)
