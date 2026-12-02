import csv,json,sys,subprocess
COL,G,OUT=sys.argv[1:4]
v=json.load(open(COL+'/Validation.json'));r=list(csv.DictReader(open(COL+'/comparison_outputs/Annual_Comparison.csv')))
res=[]
for p,exp in v['comparison_C_2055_full_precision'].items():
    row=[x for x in r if x['policy']==p and x['condition']=='C' and x['year']=='2055' and x['scope']=='GENERAL_GOVERNMENT'][0]
    for k,e in exp.items():
        a=float(row[k]); res.append({'policy':p,'metric':k,'recorded':e,'csv':row[k],'abs_diff':abs(a-float(e)),'ok':abs(a-float(e))<=1e-6*max(1,abs(float(e)))})
# main-case rows vs formal evidence Replayed_Main_Annual.csv
rep=subprocess.run(['git','--git-dir='+G,'show','cd7034983ebf857f7f1b343e87b9d16bdaaef4a0:engine/baselines/f-sq-n3-20261130/evidence/Replayed_Main_Annual.csv'],capture_output=True).stdout.decode().splitlines()
rr=list(csv.DictReader(rep)); 
print(len(rr),list(rr[0])[:8])
key=lambda x:(x['policy'],x['condition'],x['year'],x.get('scope'))
cols=[c for c in rr[0] if c in r[0]]
idx={(x['policy'],x['condition'],x['year'],x['scope']):x for x in r}
n=0;bad=0
for x in rr:
    y=idx.get((x['policy'],x['condition'],x['year'],x['scope']))
    if y is None: bad+=1;continue
    n+=1
    for c in cols:
        if x[c]!=y[c]: bad+=1;break
out={'c2055':res,'replayed_rows':len(rr),'matched_rows':n,'rows_with_diff_or_missing':bad,'cols_compared':len(cols)}
json.dump(out,open(OUT,'w'),indent=1);print(res);print(out['replayed_rows'],n,bad,len(cols))
