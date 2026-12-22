"""Keep both fixed data blocks and append artificial native 30-year paths."""
import base64
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import sys

LABELS = {
    "RF_SQ": "ROW人工・現金 SQ", "RF_F": "ROW人工・現金 F",
    "RF_N3": "ROW人工・現金 N3 共通個人税", "RF_BOTH": "ROW人工・現金 N3 置換100% 1.0",
    "RF_BOTH_08": "ROW人工・現金 N3 置換100% 0.8",
    "RF_BOTH_09": "ROW人工・現金 N3 置換100% 0.9",
    "RF_KIND": "ROW人工・現物 N3 置換100%",
    "RF_BOTH_5": "ROW人工・現金 N3 置換100% 希望5兆円",
    "RF_BOTH_30": "ROW人工・現金 N3 置換100% 希望30兆円",
}
CONTROLS = {"EF_SQ": "対外金融観測 SQ", "EF_F": "対外金融観測 F",
            "EF_N3": "対外金融観測 N3 共通個人税", "EF_BOTH": "対外金融観測 N3 置換100% 1.0",
            "EF_BOTH_08": "対外金融観測 N3 置換100% 0.8",
            "EF_BOTH_09": "対外金融観測 N3 置換100% 0.9"}
METRICS = {
    "issue":"ROW新規発行", "opening_reservation":"家計購入予約", "hh_cash_debit":"家計購入支払",
    "nfc_cash_credit":"企業旧輸出債権の現金受取", "in_kind":"輸出債権の現物交換",
    "row_bond_face":"ROW債務額面", "hh_bond_face":"家計ROW債保有額面",
    "nfc_bond_face":"企業ROW債保有額面", "coupon_paid":"ROW支払利息", "principal_paid":"ROW支払元本",
    "coupon_overdue":"ROW未払利息", "principal_overdue":"ROW延滞元本",
    "closing_nfc_deposit":"企業期末預金", "row_closing_model_deposit":"ROW期末預金",
    "repayment_funds_nfc":"企業元本返済資金",
}


def build(source, annual, target):
    prior = source.read_text(encoding="utf-8")
    fixed_blocks = [
        re.search(r"const packed='([^']+)'",prior)[1],
        re.search(r"data.push\(\.\.\.(\[.*?\])\);",prior)[1],
    ]
    original = json.loads(gzip.decompress(base64.b64decode(fixed_blocks[0])))
    fixed_new = json.loads(fixed_blocks[1])
    assert len(original)==3000 and len(fixed_new)==180
    with annual.open(newline="",encoding="utf-8") as reader:
        data = []
        for row in csv.DictReader(reader):
            case, reference = row.pop("case"), row.pop("reference")
            if case not in LABELS:
                continue
            row.pop("realised_investment",None)
            row.pop("funding_mode")
            values = {k:float(v) if v else None for k,v in row.items()}
            values["year"] = int(values["year"])
            data.append(dict(series=LABELS[case],comparator=CONTROLS[reference],
                             origin="ROW_ARTIFICIAL_NATIVE",**values))
    assert Counter(x["series"] for x in data) == dict.fromkeys(LABELS.values(),30)
    raw = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    packed = base64.b64encode(gzip.compress(raw,mtime=0)).decode()
    addition = (
        f"const rowContractsPacked='{packed}';\n"
        "const rowContractsBytes=Uint8Array.from(atob(rowContractsPacked),x=>x.charCodeAt(0));\n"
        "data.push(...await new Response(new Blob([rowContractsBytes]).stream()"
        ".pipeThrough(new DecompressionStream('gzip'))).json());\n"
    )
    page = prior.replace("const sel=document",addition+"const sel=document")
    anchor = "for(const k of [...new Set"
    page = page.replace(anchor,"Object.assign(names,"+json.dumps(METRICS,ensure_ascii=False)+");\n"+anchor)
    stock = "||/^(opening_|closing_)|_close$/.test(k)"
    page = page.replace(stock,"||/^(opening_|closing_)|_close$|_face$|^coupon_overdue$|^principal_overdue$/.test(k)")
    note = ("<p>ROW人工の追加系列はモデル上の円建て・5年償還の条件付き実計算。"
            "系列ごとの対照は同じ政策・初期倍率の固定観測経路です。</p>")
    page = page.replace("</header>",note+"</header>")
    assert all(block in page for block in fixed_blocks)
    assert json.loads(gzip.decompress(base64.b64decode(packed)))==data
    target.write_text(page,encoding="utf-8")
    print(f"PASS 106 fixed series / 3180 rows unchanged; {len(data)} new CSV rows verified")


if __name__ == "__main__":
    build(*map(Path,sys.argv[1:]))
