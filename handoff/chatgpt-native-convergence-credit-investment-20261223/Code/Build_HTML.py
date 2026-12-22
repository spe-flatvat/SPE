"""Add diagnosis and unresolved status to the fixed 140-series offline comparison."""
import csv
from html import escape
from pathlib import Path
import sys

source, cases, destination = map(Path,sys.argv[1:])
with cases.open(newline="",encoding="utf-8") as f:
    rows=list(csv.DictReader(f))
original=source.read_text(encoding="utf-8")
labels={"SQ_DIAG":"SQ・ROWなし／両方","SQ_FACE":"SQ・ROWなし／数値候補試行",
        "SQ_EXPECT":"SQ・ROWなし／期待のみ","SQ_OFF":"SQ・ROWなし／対照",
        "SQ_SAME_OPEN":"SQ・ROWなし／同一期首試行","N3_1":"N3置換100%・現金15／1.0",
        "N3_08":"N3置換100%・現金15／0.8","N3_09":"N3置換100%・現金15／0.9",
        "N3_OFF":"N3置換100%・現金15／OFF回帰","N3_REPEAT":"N3置換100%・現金15／ON再実行",
        "N3_KIND":"N3置換100%・現物交換／再実行"}
status={"COMPLETE_30":"固定経路再現","UNRESOLVED":"未収束・30年値なし",
        "DIAGNOSTIC_PREFIX":"診断区間のみ"}
table=['<section id="native-convergence"><h2>年次求解・企業資金配分の検証</h2>',
       '<p>既存140系列を保持。新規の完走政策系列は追加していません。</p>',
       '<div class="scroll"><table><thead><tr><th scope="col">条件</th><th scope="col">最終確定年</th>',
       '<th scope="col">状態</th></tr></thead><tbody>']
for row in rows:
    table.append("<tr><th scope='row'>"+escape(labels[row["case"]])+"</th><td>"+row["last"]+
                 "</td><td>"+escape(status[row["status"]])+"</td></tr>")
table.append("</tbody></table></div></section>")
section="".join(table)
assert original.count("</header>")==1 and section not in original
page=original.replace("</header>","</header>"+section)
assert page.replace(section,"")==original
destination.write_text(page,encoding="utf-8")
print("PASS fixed HTML byte identity after stripping the diagnosis panel; rows",len(rows))
