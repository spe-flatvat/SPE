import sys,collections
base={}
for l in open(sys.argv[1]):
    p=l.split()
    if p: base[p[0]]=(p[1],p[2:])
seen={}
diffs=collections.Counter()
for f in sys.argv[2:]:
    for l in open(f):
        p=l.split()
        if len(p)<3: print("nonjob",f,l[:80]); continue
        tag,pol,env=p[0],p[1],p[2:]
        arm,case=tag.split('_',1)
        bp,be=base[case]
        add=tuple(x for x in env if x not in be); rm=tuple(x for x in be if x not in env)
        diffs[(f.split('/')[-1],arm,pol==bp,add,rm, len(env)-len(set(e.split('=')[0] for e in env)))]+=1
        if tag in seen and seen[tag]!=env: print('CONFLICT',tag)
        seen[tag]=env
for k,v in diffs.items(): print(v,k)
print(len(seen),'unique jobs',collections.Counter(t.split('_')[0] for t in seen))
