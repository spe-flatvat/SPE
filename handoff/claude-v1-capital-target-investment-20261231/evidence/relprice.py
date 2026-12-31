import openpyxl,math,csv
def table(f):
    ws=openpyxl.load_workbook(f,data_only=True,read_only=True)['実数']; years=None; out={}; parent=''
    for row in ws.iter_rows(values_only=True):
        v=[x for x in row if x is not None]
        if len(v)>5 and v[0]==1994: years=v
        elif years and v and isinstance(v[0],str) and len(v)==len(years)+1:
            out.setdefault(v[0].replace('\u3000','').replace(' ',''),dict(zip(years,v[1:])))
    return out
n=table('fcm1n.xlsx'); r=table('fcm1rn.xlsx')
print([k for k in r if '国内総生産' in k or '固定' in k or '住宅' in k or '設備' in k])
NAMES={'gdp':'５．国内総生産（支出側）(1+2+3+4)','gfcf':'（１）総固定資本形成','equipment':'（ｂ）企業設備','housing':'（ａ）住宅'}
find=lambda t,v: t[v] if v in t else t[next(k for k in t if k.startswith(v[:8]))]
d={k:{y:find(n,v)[y]/find(r,v)[y] for y in find(n,v)} for k,v in NAMES.items()}
with open('Relative_Price_Annual.csv','w',newline='') as h:
    w=csv.writer(h,lineterminator='\n'); w.writerow(['calendar_year','gdp_deflator','gfcf_deflator','equipment_deflator','housing_deflator','gfcf_over_gdp','equipment_over_gdp'])
    for y in range(1994,2025):
        w.writerow([y]+[round(100*d[k][y],4) for k in ('gdp','gfcf','equipment','housing')]+[round(d['gfcf'][y]/d['gdp'][y],6),round(d['equipment'][y]/d['gdp'][y],6)])
out=[]
for k in ('gfcf','equipment'):
    rel={y:d[k][y]/d['gdp'][y] for y in range(1994,2025)}
    for a,b in [(1994,2024),(2000,2024),(2004,2024),(2009,2024),(2014,2024),(2019,2024),(1994,2014),(1994,2019),(2004,2014)]:
        end=(rel[b]/rel[a])**(1/(b-a))-1
        xs=list(range(a,b+1)); ys=[math.log(rel[x]) for x in xs]; mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
        slope=sum((x-mx)*(v-my) for x,v in zip(xs,ys))/sum((x-mx)**2 for x in xs)
        out.append((k,a,b,round(100*end,3),round(100*(math.exp(slope)-1),3),round((1+end)**49,3)))
with open('Relative_Price_Windows.csv','w',newline='') as h:
    w=csv.writer(h,lineterminator='\n'); w.writerow(['series','from','to','endpoint_annual_pct','loglinear_trend_annual_pct','cumulative_factor_49y_endpoint'])
    w.writerows(out)
for o in out: print(o)
print({y:round(d['gfcf'][y]/d['gdp'][y],3) for y in range(1994,2025,2)})
