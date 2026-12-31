"""Job files from the Claude structural baseline line (INT_SQ/F/N3).  usage: make_jobs.py h6_jobs_dir out_dir slack_out_dir"""
import sys
from pathlib import Path
src, out, slack = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
base = {l.split()[1]: l.split() for l in (src/'int.txt').read_text().splitlines() if l.strip()}
NEW = dict(SPE_DEMAND_INVESTMENT_WEIGHT='0.5', SPE_IMPORT_ELAST='0.5')
def mk(tag, pol='SQ', new=True, **kw):
    words = base[pol][:]; words[0] = tag
    env = dict(NEW) if new else {}
    env.update(kw)
    for k, v in env.items():
        words = [w for w in words if not w.startswith(k + '=')]
        if v is not None:
            words.append(f'{k}={v}')
    return ' '.join(words)
short = dict(END='2045', SPE_RESEARCH_END='2055')
files = {
 'smoke': [mk('SMOKE', END='2032', SPE_RESEARCH_END='2055')],
 'neutral': [mk('N_SQ', new=False, **short)],
 'main': [mk(f'G_{p}', p) for p in ('SQ', 'F', 'N3')],
 'diag': [mk('D_INV_SQ', SPE_IMPORT_ELAST=None), mk('D_IMP_SQ', SPE_DEMAND_INVESTMENT_WEIGHT=None)],
 'sens': [mk('S_IMP03_SQ', SPE_IMPORT_ELAST='0.3'), mk('S_IMP10_SQ', SPE_IMPORT_ELAST='1.0'), mk('S_W10_SQ', SPE_DEMAND_INVESTMENT_WEIGHT='1.0'),
          mk('S_WORKCOEF_SQ', SPE_STRUCT_PRICE='0.04', SPE_STRUCT_EXPORT_ELAST='0.3'), mk('S_UNCOND_SQ', SPE_DIAG_INVEST='DEMAND_ONLY')],
 'util': [mk('X_GOV_SQ', SPE_DIAG_GOV_SCALE='CAPACITY'), mk('X_EXP_SQ', SPE_DIAG_EXPORT_SCALE='CAPACITY'), mk('X_WEALTH_SQ', SPE_DIAG_WEALTH='OFF'),
          mk('X_ALL3_SQ', SPE_DIAG_GOV_SCALE='CAPACITY', SPE_DIAG_EXPORT_SCALE='CAPACITY', SPE_DIAG_WEALTH='OFF')],
 'credit': [mk('C_NOCRED_SQ', SPE_DIAG_CREDIT='OFF'), mk('C_LOCK_SQ', SPE_DIAG_LIQUIDITY='LOCKED'),
            mk('C_LOCKNO_SQ', SPE_DIAG_LIQUIDITY='LOCKED', SPE_DIAG_CREDIT='OFF'), mk('C_LOCKDBL_SQ', SPE_DIAG_LIQUIDITY='LOCKED', SPE_DIAG_CREDIT='DOUBLE'),
            mk('C_NOCRED_N3', 'N3', SPE_DIAG_CREDIT='OFF')],
 'shock': [mk(f'R_{t}_{p}', p, **short, **e) for p in ('SQ', 'F', 'N3') for t, e in (('CTL', {}), ('ORD', {'SPE_REAL_ORDER_PROBE': '1'}), ('INC', {'SPE_REAL_INCOME_PROBE': '1'}))]
        + [mk(f'K_{t}_SQ', SPE_DIAG_LIQUIDITY='LOCKED', **short, **e) for t, e in (('CTL', {}), ('ORD', {'SPE_REAL_ORDER_PROBE': '1'}), ('INC', {'SPE_REAL_INCOME_PROBE': '1'}))],
 'h30': [mk(f'H_{p}', p, END='2056', SPE_RESEARCH_END='2056') for p in ('SQ', 'F', 'N3')],
}
out.mkdir(exist_ok=True); slack.mkdir(exist_ok=True)
for n, l in files.items():
    (out/f'{n}.txt').write_text('\n'.join(l) + '\n')
(slack/'slack.txt').write_text('\n'.join(mk(f'L_{t}_SQ', SPE_REVIEW_CAPACITY_SCALE='1.4', **short, **e) for t, e in (('CTL', {}), ('ORD', {'SPE_REAL_ORDER_PROBE': '1'}), ('INC', {'SPE_REAL_INCOME_PROBE': '1'}))) + '\n')
print({n: len(l) for n, l in files.items()})
