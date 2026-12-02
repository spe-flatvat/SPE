import json,subprocess,hashlib,sys,os
G,COL,OUT=sys.argv[1],sys.argv[2],sys.argv[3]
sh=lambda b:hashlib.sha256(b).hexdigest()
def git(*a): return subprocess.run(['git','--git-dir='+G,*a],capture_output=True)
rd=lambda p:open(os.path.join(COL,p),'rb').read()
val=json.loads(rd('Validation.json')); ov=json.loads(rd('Output_Verification.json'))
R={}
# 1. every file in the Colab folder: size+sha256 (received hash)
allf=[]
for dp,_,fs in os.walk(COL):
    for f in fs:
        p=os.path.relpath(os.path.join(dp,f),COL); b=rd(p); allf.append({'path':p,'size':len(b),'sha256':sh(b)})
allf.sort(key=lambda x:x['path']); idx={x['path']:x for x in allf}
R['received_files']=allf
# 2. Output_Verification 134 -> stored paths
def stored(rel):
    if rel in('Dependencies.json','Validation.json'): return rel
    if rel.endswith('.log') and '/' not in rel: return 'logs/'+rel
    return 'regenerated_outputs/'+rel
m=[];
for f in ov['files']:
    p=stored(f['rel_path']); x=idx.get(p)
    m.append({'rel_path':f['rel_path'],'stored':p,'exp_size':f['size'],'exp_sha256':f['sha256'],'act_size':x and x['size'],'act_sha256':x and x['sha256'],'match':bool(x and x['size']==f['size'] and x['sha256']==f['sha256'])})
R['output_verification_map']=m
# 3. Validation 121: stored regenerated + reference (git) + recorded
st=[];tot=0;ok=0
for s,d in val['stages'].items():
    n=0;nok=0
    for f in d['files']:
        rel=d['folder'].split('/')[-1]  # unused
        p='regenerated_outputs/'+('comparison' if s=='comparison' else s)+'/'+f['path'] if s!='household' else 'regenerated_outputs/household/'+f['path']
        x=idx.get(p)
        g=git('show',d['commit']+':'+d['folder']+'/'+f['path'])
        ref=(len(g.stdout),sh(g.stdout)) if g.returncode==0 else None
        e=bool(x and ref and (x['size'],x['sha256'])==ref and ref==(f['reference']['size'],f['reference']['sha256']) and ref==(f['regenerated']['size'],f['regenerated']['sha256']) and f['exact'])
        n+=1;nok+=e
        if not e: R.setdefault('stage_mismatch',[]).append({'stage':s,'path':f['path'],'stored':x,'ref':ref})
    st.append({'stage':s,'commit':d['commit'],'folder':d['folder'],'files':n,'ok':nok,'feeds':d['feeds'],'status':d['status']});tot+=n;ok+=nok
R['stages']=st;R['stage_total']=tot;R['stage_ok']=ok
R['comparison_outputs_identical_to_regenerated_comparison']=all(idx.get('comparison_outputs/'+os.path.basename(p))and idx['comparison_outputs/'+os.path.basename(p)]['sha256']==idx[p]['sha256'] for p in idx if p.startswith('regenerated_outputs/comparison/'))
R['summary']={'received':len(allf),'ov_134_match':sum(x['match'] for x in m),'ov_n':len(m),'stage_ok':ok,'stage_total':tot,'cmp_identical':R['comparison_outputs_identical_to_regenerated_comparison']}
json.dump(R,open(OUT,'w'),ensure_ascii=False,indent=1)
print(R['summary']); print([(s['stage'],s['files'],s['ok'],len(s['feeds'])) for s in st]); print(R.get('stage_mismatch'))
