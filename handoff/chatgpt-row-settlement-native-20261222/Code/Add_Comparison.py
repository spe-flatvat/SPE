"""Add verified settlement observations to the existing standalone comparison."""
import csv
from html import escape
from pathlib import Path
import sys

LABELS = {"ROW_SQ": "SQ", "ROW_F": "F", "ROW_N3": "N3 共通個人税", "ROW_BOTH": "N3 置換100%"}
METRICS = {
    "row_current_export_invoice": "当年輸出請求",
    "row_current_export_cash": "当年輸出現金",
    "row_old_export_cash_received_by_nfc": "旧輸出債権回収・企業",
    "row_old_export_cash_received_by_fin": "旧輸出債権回収・金融",
    "row_old_export_cash_received_by_other": "旧輸出債権回収・その他",
    "row_linked_import_cash": "輸出関連の輸入現金",
    "row_export_unpaid_close": "輸出未収残高",
    "row_closing_model_deposit": "ROW期末預金",
    "row_bop_auto_funding": "BOP自動補填",
}


def cell(value):
    if value == "":
        return "—"
    value = float(value)
    return f"{0. if abs(value) < 1e-8 else value:,.3f}"


source, data, destination = map(Path, sys.argv[1:])
with data.open(encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle))
base = source.read_text(encoding="utf-8")
page = ['<section id="row-settlement"><h2>海外決済の年次診断</h2>',
        '<p>4政策のON-1再実行で観測した現金の実受取人。既存規則での条件付き経路。金額は兆円。</p>']
for code, label in LABELS.items():
    cases = [line for line in rows if line["case"] == code]
    assert [int(line["year"]) for line in cases] == list(range(2026, 2056))
    page.extend((f"<details><summary>{escape(label)}</summary><div class='scroll'><table>",
                 '<thead><tr><th scope="col">年</th>',
                 *[f'<th scope="col">{escape(name)}</th>' for name in METRICS.values()],
                 '</tr></thead><tbody>'))
    for line in cases:
        page.append("<tr><th scope='row'>" + line["year"] + "</th>" +
                    "".join(f"<td>{cell(line[k])}</td>" for k in METRICS) + "</tr>")
    page.append("</tbody></table></div></details>")
page.append("</section>")
anchor = "</header>"
assert base.count(anchor) == 1
section = "".join(page)
rendered = base.replace(anchor, anchor + section)
assert rendered.count(section) == 1 and rendered.replace(section, "") == base
destination.write_text(rendered, encoding="utf-8")
print(f"PASS {len(rows)} ROW CSV rows rendered; previous HTML retained byte for byte after removing the added section")
