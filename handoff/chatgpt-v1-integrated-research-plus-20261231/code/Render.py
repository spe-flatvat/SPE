"""Make the offline comparison page from the collected annual CSV."""
from pathlib import Path
import pandas as pd

delivery = Path(__file__).resolve().parent.parent
rows = pd.read_csv(delivery / "data/Annual.csv")
display = rows.drop(columns=["screening_reason", "nfc_operating_cash"])
payload = display.to_json(orient="split", index=False, force_ascii=False, double_precision=9).replace("<", r"\u003c")
template = (delivery / "code/Comparison.template.html").read_text()
(delivery / "Comparison.html").write_text(template.replace("__DATA__", payload))
