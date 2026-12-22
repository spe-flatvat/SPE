"""Append only completed native observation series to the fixed offline comparison."""
import base64
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import sys

LABELS = {
    "EF_SQ": "対外金融観測 SQ",
    "EF_F": "対外金融観測 F",
    "EF_N3": "対外金融観測 N3 共通個人税",
    "EF_BOTH": "対外金融観測 N3 置換100% 1.0",
    "EF_BOTH_08": "対外金融観測 N3 置換100% 0.8",
    "EF_BOTH_09": "対外金融観測 N3 置換100% 0.9",
}
NAMES = {
    "opening_hh_deposit": "家計期首預金",
    "closing_hh_deposit": "家計期末預金",
    "opening_export_claim": "期首輸出債権",
    "closing_export_claim": "期末輸出債権",
    "current_export_cash": "当年輸出現金",
    "export_new_unpaid": "当年輸出未収",
    "export_old_recovery": "旧輸出債権回収",
    "export_assigned_face": "輸出債権の保有者変更額",
    "demand_nfc": "企業の信用要求",
    "principal_nfc": "企業の元本返済",
    "arrears_nfc_close": "企業の期末延滞",
    "approved_nfc": "企業信用承認",
    "executed_nfc": "企業信用実行",
}


def build(source, annual, destination):
    page = source.read_text(encoding="utf-8")
    packed = re.search(r"const packed='([^']+)'", page)[1]
    original = json.loads(gzip.decompress(base64.b64decode(packed)))
    assert set(Counter(row[0] for row in original).values()) == {30} and len(original) == 3000
    with annual.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    counts = Counter(row["case"] for row in rows)
    assert set(counts) <= LABELS.keys() and set(counts.values()) == {30}
    additions = []
    for row in rows:
        case = row.pop("case")
        row.pop("mode")
        row.pop("realised_investment", None)
        numbers = {k: float(v) if v else None for k, v in row.items()}
        numbers["year"] = int(numbers["year"])
        comparator = "EF_BOTH" if case in ("EF_BOTH_08", "EF_BOTH_09") else "EF_SQ"
        additions.append(dict(series=LABELS[case], origin="EXTERNAL_FINANCE_OBSERVATION",
                              comparator=LABELS[comparator], **numbers))
    anchor = "const sel=document"
    assert page.count(anchor) == 1
    payload = json.dumps(additions, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    page = page.replace(anchor, "data.push(..." + payload + ");\n" + anchor)
    selector = "Object.keys(data[0]).filter"
    assert page.count(selector) == 1
    page = page.replace(selector, "[...new Set(data.flatMap(Object.keys))].filter")
    labels = "for(const k of [...new Set"
    assert page.count(labels) == 1
    page = page.replace(labels, "Object.assign(names," + json.dumps(NAMES, ensure_ascii=False) + ");\n" + labels)
    stock = "||/_close$/.test(k)"
    assert page.count(stock) == 1
    page = page.replace(stock, "||/^(opening_|closing_)|_close$/.test(k)")
    note = ("<p>対外金融観測の追加系列は現行経済規則での実計算。"
            "0.8・0.9は2041年の初期GDP倍率で、1.0との差を表示します。</p>")
    page = page.replace("</header>", note + "</header>")
    assert re.search(r"const packed='([^']+)'", page)[1] == packed
    assert json.loads(re.search(r"data.push\(\.\.\.(\[.*?\])\);", page)[1]) == additions
    destination.write_text(page, encoding="utf-8")
    print(f"PASS fixed packed rows {len(original)} identical; {len(additions)} new CSV rows verified")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
