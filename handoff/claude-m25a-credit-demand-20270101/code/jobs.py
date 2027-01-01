import sys
rep=open('/home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/config/Representative.txt').read().splitlines()
H='SPE_M25A_HH_MORTGAGE={} SPE_M25A_HH_TERM=25'; N='SPE_M25A_NFC_CASH_TARGET={}'
V={'V0':'','H':H.format(0.8),'N':N.format(1),'HN':H.format(0.8)+' '+N.format(1),'H4':H.format(0.4),'N5':N.format(0.5)}
def job(v,line):
    tag,pol,env=line.split(' ',2)
    return ' '.join(x for x in (f'{v}_{tag}',pol,env,V[v]) if x)
out=sys.argv[1]
order=[('V0',['ZERO_F']),('HN',None),('H',None),('N',None),('V0',['M05_SQ']),('H4',['ZERO_SQ','ZERO_F','ZERO_N3']),('N5',['ZERO_SQ','ZERO_F','ZERO_N3'])]
jobs=[job(v,l) for v,cs in order for l in rep if cs is None or l.split()[0] in cs]
open(out+'/jobs_all.txt','w').write('\n'.join(jobs)+'\n')
print(len(jobs))
