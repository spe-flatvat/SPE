"""Build the PDF comparison report from the delivered Markdown/figures (no numbers are retyped).
Usage: python3 -I Build_PDF.py SRC_DIR(handoff/claude-integrated-policy-comparison-20261211) OUT_DIR
Needs: python-markdown, google-chrome (headless)."""
import csv, html, re, subprocess, sys
from pathlib import Path
import markdown

SRC, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
FIG = (SRC / "Figures").as_uri()
def md2html(text):
    text = text.replace("](../Figures/", f"]({FIG}/").replace("](Figures/", f"]({FIG}/")
    text = re.sub(r"\[([^\]]+)\]\((?:Reports/|RP024_Handoff|README_Run)[^)]*\)", r"\1", text)  # md links -> plain text
    return markdown.markdown(text, extensions=["tables", "sane_lists"])
rep = md2html((SRC / "Report.md").read_text(encoding="utf-8"))
names = ["01_Economic_Growth", "02_Households", "03_Investment_Supply", "04_Fiscal", "05_Crisis", "06_Fiscal_Outlays_Reconstruction", "07_Sensitivity", "08_Change_vs_M20"]
apps = "".join(f'<section class="wide">{md2html((SRC/"Reports"/(n+".md")).read_text(encoding="utf-8"))}</section>' for n in names)
rows = list(csv.DictReader(open(SRC / "RP024_Handoff.csv", encoding="utf-8")))
rp = ['<section class="wide"><h1>付録 RP-024 引継ぎ(要点)</h1><p>候補の整理のみ。RP-024は発行しない。施策本文は変更していない。全文・根拠は <code>RP024_Handoff.md / .csv</code>(40件)。</p>',
      "<table><tr><th>ID</th><th>区分</th><th>文書</th><th>箇所</th><th>修正候補</th><th>判断</th></tr>"]
for r in rows:
    rp.append("<tr>" + "".join(f"<td>{html.escape(r[k])}</td>" for k in ("id", "category_name", "document_path", "section_line", "correction_candidate", "decision_needed")) + "</tr>")
rp.append("</table></section>")
css = """
@page{size:A4;margin:16mm 14mm 16mm 14mm;@bottom-center{content:'DRAFT・正式採用なし・M20固定成果不変・未収束系列は参考扱い ｜ SQ/F/N3 独立検算(9b687e8c) ｜ ' counter(page) ' / ' counter(pages);font-size:6.8pt;color:#666}} @page wide{size:A4 landscape;margin:12mm 10mm 14mm 10mm}
body{font-family:'Noto Sans CJK JP',sans-serif;font-size:9.2pt;line-height:1.55;color:#1a1a1a}
section.wide{page:wide;break-before:page;font-size:8.2pt}
h1{font-size:15pt;border-bottom:1.5px solid #333;padding-bottom:3px;margin-top:0} h2{font-size:11.5pt;margin-top:14px;border-left:4px solid #0072B2;padding-left:6px} h3{font-size:10pt}
table{border-collapse:collapse;width:100%;margin:6px 0;font-size:7.4pt;break-inside:auto} tr{break-inside:avoid}
th,td{border:.5px solid #999;padding:2px 4px;vertical-align:top} th{background:#eef2f6} td:not(:first-child){}
code{font-size:.9em;background:#f3f3f3;padding:0 2px} img{max-width:100%;max-height:150mm}
.cover{break-after:page;padding-top:55mm} .cover h1{font-size:22pt;border:none} .cover .st{border:2px solid #D55E00;padding:8px 12px;margin:14px 0;font-weight:bold}
.cover td{font-size:8.5pt;border:none;border-bottom:.5px solid #ccc}

"""
cover = f"""<div class="cover"><h1>SQ / F / N3 共通統合実計算成果<br>独立検算・総合政策比較レポート(PDF版)</h1>
<div class="st">DRAFT / 検算ドラフト。正式採用・Acceptance・Finding Close・Freeze・DecisionLog更新・main変更・施策本文変更は行っていない。未収束系列は参考扱い。単一スコア・総合順位は付けない。</div>
<table><tr><td>検算対象</td><td>9b687e8c56206df5f28eb7eb9b06651f74f46204(handoff/chatgpt-common-integrated-runner-20261211)</td></tr>
<tr><td>依頼</td><td>385229a5071918921d5edf8d677f51f4b42384f6</td></tr>
<tr><td>M20固定</td><td>8641866a9012ed76ba093542a41b0cc4a2e6009c(不変)</td></tr>
<tr><td>元の成果物</td><td>work/claude-handoff の handoff/claude-integrated-policy-comparison-20261211/ (Commit affe0c8a1a71099c4fc5542af0058297a5e0aa17)</td></tr>
<tr><td>候補設定</td><td>C4.3 AC01_AC07 / F VAT25%暫定 / REGIME・R2・乗数1・ITERATE / 余剰OFF / 金利上乗せ0pp</td></tr>
<tr><td>構成</td><td>総合報告書 → 付録A 分冊01〜08 → 付録B RP-024要点</td></tr></table></div>"""
doc = f'<html><head><meta charset="utf-8"><style>{css}</style></head><body>{cover}<section>{rep}</section>{apps}{"".join(rp)}</body></html>'
h = OUT / "_build.html"; h.write_text(doc, encoding="utf-8")
pdf = OUT / "SQ_F_N3_Comparison_Report_20261211.pdf"
subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", h.as_uri()], check=True, capture_output=True)
h.unlink(); print(pdf, pdf.stat().st_size)
