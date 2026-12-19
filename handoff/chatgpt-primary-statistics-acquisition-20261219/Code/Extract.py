"""Extract narrow official-statistics slices with workbook coordinates."""
from collections import Counter
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import unicodedata

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "Data/Raw"
OUT = ROOT / "Data/Extracted"
SNA = "https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/"
BOJ = "https://www.boj.or.jp/statistics/sj/"
IPSS = "https://www.ipss.go.jp/ss-cost/j/fsss-R06/"
YEARS = (2023, 2024)
SNA_SECTOR = {
    "i2":"非金融法人企業","i3":"金融機関","i4":"一般政府","i5":"家計（個人企業を含む）","i6":"NPISH",
    "c1":"非金融法人企業","c2":"金融機関","c3":"一般政府","c4":"家計（個人企業を含む）","c5":"NPISH",
    "si11":"非金融法人企業","si21":"金融機関","si3":"一般政府","si4":"家計（個人企業を含む）","si5":"NPISH",
    "a4":"海外","ss5":"対外勘定","s9":"一般政府→家計","s10":"雇主・家計",
}
BOJ_CODES = {1:"金融機関",2:"非金融法人企業",21:"民間非金融法人企業",22:"公的非金融法人企業",
             3:"一般政府",31:"中央政府",32:"地方公共団体",33:"社会保障基金",331:"公的年金",
             4:"家計",5:"NPISH",6:"海外"}


def write(path, rows):
    assert rows
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def label(cells):
    return " | ".join(str(c.value).strip() for c in cells if c.value is not None and str(c.value).strip())


def add(rows, file, sheet, cell, period, basis, kind, unit, sector, item, series="", column=""):
    value = cell.value
    number = type(value) in (float,int)
    rows.append(dict(raw_file=file, sheet=sheet.title, cell=cell.coordinate, period=period, period_basis=basis,
                     account_kind=kind, price_basis="nominal", unit=unit, sector=sector, item=item,
                     series_or_instrument=series, column_header=column, value=value if number else "",
                     status="OBSERVED" if number else "SOURCE_BLANK_OR_MARKER", source_marker="" if number else value))


def extract_sna(file,w):
    result=[]
    code = file[4:-8]
    for s in w:
        stock = code.startswith(("si","ss","sc"))
        grouped = code in {"s6","ss3","s9","s10"}
        if stock and not grouped and s != w.worksheets[0]:
            continue
        if not stock and not grouped and s.title != "実数" and not s.title.startswith(("年度","暦年")):
            continue
        mode = "CY_END" if stock else ("CY" if s.title.startswith("暦年") else "FY")
        if grouped:
            starts = [(c.column, y) for c in s[5] for y in YEARS if str(y) in str(c.value)]
            width = 4 if code in ("s6","ss3") else 3
            columns = [(c+j,y,label(s.cell(i,c+j) for i in (6,7) if i==6 or code in ("s9","s10")))
                       for c,y in starts for j in range(width)]
            first = 8 if code != "s9" else 9
        else:
            matches = [(r, [c for c in s[r][1:] if c.value in YEARS]) for r in range(5,11)]
            header, year_cells = next((r,c) for r,c in matches if len(c)==len(YEARS))
            columns = [(c.column,c.value,"") for c in year_cells]
            first = header+1
        for row in list(s.rows)[first-1:]:
            item = label(row[:1])
            if not item or not any(type(c.value) in (int,float) for c in row[1:]):
                continue
            for col,y,h in columns:
                sector = h if code in ("s6","ss3") else SNA_SECTOR.get(code,"一国経済")
                kind = "STOCK" if stock else ("FINANCIAL_FLOW" if "金融" in s.title else "FLOW")
                unit = "percent" if "貯蓄率" in item else "JPY_BILLION"
                add(result,file,s,row[col-1],y,mode,kind,unit,sector,item,column=h)
    return result


def extract_boj(file,w):
    out=[]
    if file == "sjfy.xlsx":
        for first, kind, period, basis in ((1,"FINANCIAL_FLOW","2025","FY"),
                                           (19,"STOCK","2026-03-31","DATE"),
                                           (45,"ADJUSTMENT","2025","FY")):
            left,right=w[str(first)],w[str(first+1)]
            for r in range(12,72):
                code=left.cell(r,3).value
                item=label(left[r][3:6])
                if not code or not item: continue
                for s in (left,right):
                    for col in range(1,s.max_column):
                        sector=s.cell(10,col).value
                        if sector not in BOJ_CODES: continue
                        for c in (col,col+1):
                            side=s.cell(11,c).value
                            assert side in ("資産(A)","負債(L)")
                            add(out,file,s,s.cell(r,c),period,basis,kind,"JPY_100_MILLION",
                                BOJ_CODES[sector],item,code,side)
    elif file == "sjlong.xlsx":
        choices={11:"FINANCIAL_FLOW",13:"FINANCIAL_FLOW",14:"FINANCIAL_FLOW",15:"FINANCIAL_FLOW",
                 17:"FINANCIAL_FLOW",29:"STOCK",33:"STOCK",35:"STOCK",37:"STOCK",
                 39:"STOCK",41:"STOCK",55:"ADJUSTMENT",56:"ADJUSTMENT",64:"STOCK",67:"STOCK"}
        for name,kind in choices.items():
            s=w[str(name)]
            dates={"2024CY","2024FY","2025CY","2025FY","2024/4Q","2025/1Q","2026/1Q","2026/2Q"}
            active=[]
            section=""
            for row in s.rows:
                periods=[c for c in row if isinstance(c.value,str) and c.value in dates]
                if periods:
                    active=periods
                    continue
                title=label(row[:6])
                if title and not any(type(c.value) in (int,float) for c in row[6:]):
                    section=title
                if not active or not title or not any(type(c.value) in (int,float) for c in row[6:]):
                    continue
                for c in active:
                    period=c.value
                    basis="FY" if period.endswith("FY") else ("CY" if period.endswith("CY") else "QUARTER")
                    if kind=="STOCK": basis+="_END"
                    add(out,file,s,row[c.column-1],period,basis,kind,"JPY_100_MILLION",section,
                        title,row[2].value)
    else:
        for s in w:
            group=""
            for row in s.rows:
                p=label(row[:5])
                if p and not any(type(c.value) in (int,float) for c in row[5:]):
                    group=p
                if p and any(type(c.value) in (int,float) for c in row[5:]):
                    for c in row[5:]:
                        if type(c.value) in (int,float):
                            add(out,file,s,c,"2026-03-31","DATE","STOCK","JPY_100_MILLION",group,p)
    return out


def extract_ipss(file,w):
    out=[]
    for s in w:
        if file=="R06-14.xlsx":
            for r in range(10,s.max_row+1):
                y=s.cell(r,2).value
                if y not in YEARS: continue
                for c in range(4,13):
                    item=label(s.cell(h,c) for h in (7,8,9))
                    add(out,file,s,s.cell(r,c),y,"FY","FLOW","JPY_100_MILLION","社会保障財源",item)
        elif file=="R06-31.xlsx":
            for c in s[6]:
                if c.value not in YEARS: continue
                for r in range(9,s.max_row+1):
                    p=label(s[r][1:4])
                    if p and type(s.cell(r,c.column).value) in (int,float):
                        add(out,file,s,s.cell(r,c.column),c.value,"FY","FLOW","JPY_MILLION","制度別社会保障給付費",p)
        elif s.title[-1] in "1234":
            for r in range(16,s.max_row+1):
                p=label(s[r][1:2])
                if not p or not any(type(c.value) in (int,float) for c in s[r][2:]): continue
                for c in range(3,s.max_column+1):
                    h=label(s.cell(i,c) for i in range(6,15))
                    if h:
                        add(out,file,s,s.cell(r,c),2024,"FY","FLOW","JPY_MILLION",p,h)
    return out


def mof_extract(file):
    raw=subprocess.check_output(["pdftotext","-layout",str(RAW/file),"-"],text=True)
    tables={1:("売上高",("全産業",)),2:("営業利益",("全産業",)),3:("経常利益",("全産業",)),
            6:("利益剰余金",("全産業",)),7:("",("人件費",)),8:("設備投資",("全産業",)),
            10:("",("短期借入金","長期借入金","金")),11:("",("内部留保",))}
    results=[]
    for page,p in enumerate(raw.split("\f"),1):
        lines=p.splitlines()
        heading=next((re.search(r"第([0-9]+)表",unicodedata.normalize("NFKC",l)) for l in lines
                      if re.search(r"第[0-9]+表",unicodedata.normalize("NFKC",l))),None)
        if not heading or int(heading[1]) not in tables: continue
        table = int(heading[1])
        name, wanted=tables[table]
        for i,l in enumerate(lines,1):
            first=re.search(r"[-▲]?\s*\d[\d,]*,\d{3}",l)
            if not first:continue
            key="".join(l[:first.start()].split())
            if key not in wanted:continue
            vals=re.findall(r"\d[\d,]*(?:\.\d+)?",l[first.start():])
            assert len(vals)==10,(table,l)
            for year, idx in ((2023,6),(2024,8)):
                results.append(dict(raw_file=file,pdf_page=page,printed_table=table,line=i,period=year,
                    period_basis="FY_END" if table in (6,10) else "FY",price_basis="nominal",
                    unit="JPY_100_MILLION",sector="法人企業統計・全産業（金融業・保険業除く）",
                    item=name or ("現金・預金" if key=="金" else key),value=int(vals[idx].replace(",",""))))
    assert len(results)==20,results
    return results


def pension_extract(file):
    text = subprocess.check_output(["pdftotext", "-f", "13", "-l", "13", "-layout",
                                    str(RAW/file), "-"], text=True)
    rows = []
    targets = (("資産額（令和５年度末）", 2023, "FY_END", "年金積立金資産額"),
               ("資産額（令和６年度末）", 2024, "FY_END", "年金積立金資産額"),
               ("収益額（注１）", 2024, "FY", "運用収益額"))
    for match,year,basis,item in targets:
        lines = [(i,line) for i,line in enumerate(text.splitlines(),1) if line.lstrip().startswith(match)]
        assert len(lines)==1,match
        i,line=lines[0]
        values=re.findall(r"\d[\d,]*",line.lstrip()[len(match):])
        assert len(values)==3,(match,values)
        for sector,v in zip(("合計","厚生年金","国民年金"),values,strict=True):
            rows.append(dict(raw_file=file,pdf_page=13,printed_table="2-1",line=i,
                period=year,period_basis=basis,price_basis="nominal",unit="JPY_100_MILLION",
                sector=sector,item=item,value=int(v.replace(",",""))))
    return rows


def main():
    led=[]
    OUT.mkdir(exist_ok=True)
    for file in sorted(RAW.iterdir()):
        n=file.name
        if n.startswith("2024"):
            url=SNA+"tables/"+n; index=SNA+"2024_kaku_top.html"; agency="内閣府"; version="2024年度年次推計・2020年基準・2008SNA"; terms="https://www.cao.go.jp/notice/rule.html"
            fn=extract_sna
        elif n.startswith("sj"):
            url=BOJ+n; index=BOJ+"index.htm"; agency="日本銀行"; version="2025年度確報 2026-09-17" if n=="sjfy.xlsx" else "2026-12-17公表"
            terms="https://www.boj.or.jp/about/copyright.htm"; fn=extract_boj
        elif n.startswith("R06"):
            part={"R06-syukei2.xlsx":"2","R06-14.xlsx":"3","R06-31.xlsx":"4"}[n]
            url=IPSS+part+"/"+n; index=IPSS+"fsss_R06.html"; agency="国立社会保障・人口問題研究所"; version="2024年度社会保障費用統計 2026-07-29"
            terms="https://www.ipss.go.jp/site-ad/link/anlink.html"; fn=extract_ipss
        elif n=="MHLW_001618016.pdf":
            url="https://www.mhlw.go.jp/content/001618016.pdf"; index=url
            agency="厚生労働省"; version="令和6年度 年金積立金の運用状況について"
            terms="https://www.mhlw.go.jp/chosakuken/"
        elif n=="MOF_r6.pdf":
            index="https://www.mof.go.jp/pri/reference/ssc/results/nenpou.htm";url=index.rsplit("/",1)[0]+"/r6.pdf"
            agency="財務省";version="2024年度年次別調査結果概要 2025-09-01";terms="https://www.mof.go.jp/about_mof/notice/index.html"
        else: raise ValueError(n)
        if file.suffix==".xlsx":
            with file.open("rb") as stream:
                w=load_workbook(stream,data_only=True)
                data=fn(n,w)
                w.close()
        else:
            data = pension_extract(n) if n.startswith("MHLW") else mof_extract(n)
        assert data
        name=file.stem+".csv"
        write(OUT/name,data)
        counts=Counter(r.get("status","OBSERVED") for r in data)
        led.append(dict(raw_file=n, classification="OFFICIAL_PUBLISHED_NUMERIC_TABLE" if file.suffix==".pdf" else "OFFICIAL_WORKBOOK",
                        agency=agency,version=version,retrieved_jst="2026-12-19",index_url=index,raw_url=url,
                        terms_url=terms,bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                        extracted_file=name,observed=counts["OBSERVED"],missing_marker=counts["SOURCE_BLANK_OR_MARKER"],
                        periods=";".join(sorted({str(r["period"]) for r in data})),units=";".join(sorted({r["unit"] for r in data})),
                        locator="sheet:cell" if file.suffix==".xlsx" else "PDF page:printed table:line"))
    write(ROOT/"Source_Ledger.csv",led)
    print(len(led),sum(r["observed"] for r in led),sum(r["missing_marker"] for r in led))


if __name__=="__main__":
    main()
