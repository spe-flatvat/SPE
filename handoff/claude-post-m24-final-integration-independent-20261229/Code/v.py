import csv,hashlib,os
m={r['path']:r for r in csv.DictReader(open('Manifest.csv'))}
s={l.split('  ',1)[1].strip():l.split()[0] for l in open('SHA256SUMS')}
rs={r['path']:r for r in csv.DictReader(open('Raw_Source_Manifest.csv'))}
have=sorted(os.path.relpath(os.path.join(d,f),'.') for d,_,fs in os.walk('.') for f in fs)
def h(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
bad=[p for p in m if not os.path.exists(p) or os.path.getsize(p)!=int(m[p]['bytes']) or h(p)!=m[p]['sha256']]
print('manifest',len(m),'bad',len(bad),'sums',len(s),'same set',set(m)==set(s))
print('not in manifest',[p for p in have if p not in m])
k=[p for p in have if p.startswith('Raw/')]
print('raw present',len(k),'match raw manifest',sum(p in rs and h(p)==rs[p]['sha256'] and os.path.getsize(p)==int(rs[p]['bytes']) for p in k))
import collections
c=collections.Counter(p.split('/')[1] for p in rs); print('raw cases',len(c),sorted(set(c.values())),'total',len(rs),'bytes',sum(int(r['bytes']) for r in rs.values()))
