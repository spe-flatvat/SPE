import json,subprocess,hashlib,sys
G=sys.argv[1]; dep=json.load(open(sys.argv[2])); out=sys.argv[3]
def git(*a): return subprocess.run(['git','--git-dir='+G,*a],capture_output=True)
cs=sorted({r['commit'] for r in dep})
tags={'s':'cd441e1c24d79ebd0ea9eb718081bf201deeed68','d':'b1ef97216018c737e7675a9dced5b474ea457504'}
reach={}
for c in cs:
    r=[t for t in tags if git('merge-base','--is-ancestor',c,'refs/tags/'+t).returncode==0]
    reach[c]=r
res=[];bad=[]
for r in dep:
    b=git('show',r['commit']+':'+r['path'])
    ok=b.returncode==0 and len(b.stdout)==r['size'] and hashlib.sha256(b.stdout).hexdigest()==r['sha256']
    res.append({'commit':r['commit'],'path':r['path'],'expected_size':r['size'],'expected_sha256':r['sha256'],'actual_size':len(b.stdout),'actual_sha256':hashlib.sha256(b.stdout).hexdigest(),'match':ok})
    if not ok: bad.append(r['path'])
summ={'commits':len(cs),'reachable_from_tags_only':sum(1 for c in cs if reach[c]),
 'via_source_tag':sum(1 for c in cs if 's' in reach[c]),'only_via_claude_deps_tag':sorted(c for c in cs if reach[c]==['d']),
 'unreachable':[c for c in cs if not reach[c]],'originals':len(dep),'matched':sum(x['match'] for x in res),'mismatch_paths':bad}
json.dump({'summary':summ,'originals':res},open(out,'w'),ensure_ascii=False,indent=1)
print(json.dumps(summ,ensure_ascii=False,indent=1))
