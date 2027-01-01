import csv,hashlib,subprocess,os,collections
G=['/usr/bin/git','-C','/home/claude/h4/n']
idx=list(csv.DictReader(open('/home/claude/h27/work/Raw_Index.csv',encoding='utf-8-sig')))
trees={}
for (c,) in sorted({(r['source_commit'],) for r in idx}):
    paths=collections.defaultdict(list)
    for r in idx:
        if r['source_commit']==c: paths[os.path.dirname(r['source_path'])].append(r)
    for d in paths:
        out=subprocess.run(G+['ls-tree','-r',c,d+'/'],capture_output=True,text=True,check=True).stdout
        for line in out.splitlines():
            meta,p=line.split('\t');trees[(c,p)]=meta.split()[2]
oids=sorted({trees[(r['source_commit'],r['source_path'])] for r in idx})
print('files',len(idx),'blobs',len(oids))
for i in range(0,len(oids),300):
    subprocess.run(G+['-c','fetch.negotiationAlgorithm=noop','fetch','-q','origin','--no-tags','--no-write-fetch-head','--filter=blob:none','--stdin'],input='\n'.join(oids[i:i+300])+'\n',text=True,check=True)
bad=0
p=subprocess.Popen(G+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for r in idx:
    p.stdin.write((trees[(r['source_commit'],r['source_path'])]+'\n').encode());p.stdin.flush()
    n=int(p.stdout.readline().split()[2]);b=p.stdout.read(n);p.stdout.read(1)
    if hashlib.sha256(b).hexdigest()!=r['sha256']: bad+=1
    out=os.path.join('/home/claude/h27/work/base',r['case'],r['path'].split('/',2)[2])
    os.makedirs(os.path.dirname(out),exist_ok=True);open(out,'wb').write(b)
print('written',len(idx),'sha mismatch',bad)
