import json,csv,re,html
Rr=json.load(open('/tmp/cv/render.json'))
T='/tmp/tg/handoff/chatgpt-common-economic-fiscal-comparison-20261129/'
A={(r['policy'],r['condition'],int(r['year']),r['scope']):r for r in csv.DictReader(open(T+'Annual_Comparison.csv',encoding='utf-8'))}
CU={(r['policy'],r['condition'],r['scope'],r['variant']):r for r in csv.DictReader(open(T+'Cumulative_Comparison.csv',encoding='utf-8'))}
print(sorted({k[3] for k in CU}))
def cells(h):
    rows=re.findall(r'<tr>(.*?)</tr>',h,flags=re.S)
    return [[html.unescape(re.sub('<[^>]+>','',c)) for c in re.findall(r'<td>(.*?)</td>',r,flags=re.S)] for r in rows if '<td>' in r]
def fmt(x,d=2):
    return 'N/A' if x is None else f'{x:,.{d}f}'
def num(s):
    return None if s in('N/A','') else float(s)
# 1) detail table at 2055 vs csv
M=['real_gdp_trn','nominal_gdp_trn','population','real_pc_yen','deflator_index','effective_labor','risk_factor','input_inflation_pct','primary_revenue','primary_expenditure','income_tax','consumption_tax','corporate_tax','social_contributions','pb','balance','net_interest','conditional_debt','conditional_assets','conditional_uncovered_accrual_need','pb_pct_gdp','conditional_debt_pct_gdp','pension','medical','care']
cnt=0;bad=[]
for st,v in Rr['out'].items():
    c,s=st.split('|')
    rows=cells(v['detail'])
    assert len(rows)==25
    for k,row in zip(M,rows):
        vals=[num(A[(p,c,2055,s)][k]) for p in('F','SQ','N3')]
        exp=[fmt(x) for x in vals]
        exp+= [fmt(None if vals[0] is None or vals[1] is None else vals[0]-vals[1]), fmt(None if vals[2] is None or vals[1] is None else vals[2]-vals[1])]
        got=[x for x in row[2:]]
        cnt+=1
        if [x.replace(',','') for x in got]!=[x.replace(',','') for x in exp]: bad.append((st,k,got,exp))
print('detail rows',cnt,'bad',len(bad)); print(bad[:5])
# 2) cumulative table vs Cumulative_Comparison
cb=[];cc=0
for st,v in Rr['out'].items():
    c,s=st.split('|'); rows=cells(v['cumulative'])
    key={'累積実質GDP差（対SQ）':'sum_delta_vs_SQ_real_gdp_trn','累積PB':'sum_pb','累積収支':'sum_balance','累積純利払い':'sum_net_interest'}
    for row in rows:
        k=key[row[0]]
        for p,g in zip(('F','SQ','N3'),row[1:]):
            # variant: find main
            cands=[r for (pp,cond,ss,var),r in CU.items() if pp==p and cond==c and ss==s]
            r=cands[0]
            e=r[k]; cc+=1
            if row[0].startswith('累積実質')and p=='SQ': e='0'
            gn=num(g.replace(',','')); en=num(e)
            if (gn is None)!=(en is None) or (gn is not None and abs(gn-en)>6e-4): cb.append((st,row[0],p,g,e,[x['variant'] for x in cands]))
print('cumulative cells',cc,'bad',len(cb)); print(cb[:8])
