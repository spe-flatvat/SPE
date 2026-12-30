"""Job lines = Work job lines (50y) + research switches.  usage: make_jobs.py Jobs.txt outdir"""
import sys,re
from pathlib import Path
base={l.split()[1]:l.split(None,2)[2].strip() for l in Path(sys.argv[1]).read_text().splitlines() if l.strip()}
out=Path(sys.argv[2])
C='SPE_STRUCT_CFC=REPLACEMENT_COST'; K='SPE_STRUCT_CAPITAL=USER_COST'; P='SPE_STRUCT_PRICE=0.1'; X='SPE_STRUCT_EXPORT_ELAST=0.6'; A='SPE_STRUCT_ALLOC=SYMMETRIC SPE_SHIFT=NONE'
INT=[C,K,P,X,A]
def line(tag,pol,extra,end=2075):
    env=base[pol]
    if end!=2075: env=env.replace('END=2075 SPE_RESEARCH_END=2075',f'END={end} SPE_RESEARCH_END={max(end,2055)}')
    return f"{tag} {pol} {env} {' '.join(extra)}".rstrip()
def write(name,lines): (out/name).write_text('\n'.join(lines)+'\n')
write('smoke.txt',[line('SMOKE_INT_SQ','SQ',INT,2032)])
write('int.txt',[line(f'INT_{p}',p,INT) for p in ('SQ','F','N3')])
write('diag.txt',[line('D_CFC_SQ','SQ',[C]),line('D_CAP_SQ','SQ',[C,K]),line('D_PRICE_SQ','SQ',[P]),line('D_EXP_SQ','SQ',[X]),line('D_ALLOC_SQ','SQ',[A]),line('NEUTRAL_SQ','SQ',[],2045)])
write('sens.txt',[line('S_PRICE25_SQ','SQ',[C,K,'SPE_STRUCT_PRICE=0.25',X,A]),line('S_EXP10_SQ','SQ',[C,K,P,'SPE_STRUCT_EXPORT_ELAST=1.0',A]),
    line('S_ALLOCALL_SQ','SQ',[C,K,P,X,'SPE_STRUCT_ALLOC=SYMMETRIC_ALL SPE_SHIFT=NONE']),line('S_KHIGH_SQ','SQ',INT+['SPE_STRUCT_CAPITAL_RATIO=1.15']),line('S_KLOW_SQ','SQ',INT+['SPE_STRUCT_CAPITAL_RATIO=0.85']),
    line('S_NOPRICE_SQ','SQ',[C,K,A])])
sh=[]
for p in ('SQ','F','N3'):
    sh+= [line(f'R_CTL_{p}',p,INT,2045),line(f'R_ORD_{p}',p,INT+['SPE_REAL_ORDER_PROBE=1'],2045),line(f'R_INC_{p}',p,INT+['SPE_REAL_INCOME_PROBE=1'],2045)]
write('shock.txt',sh)
sl=['SPE_REVIEW_CAPACITY_SCALE=1.4']
