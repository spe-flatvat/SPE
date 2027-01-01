"""Cell-traceable loader for the Work primary-statistics extraction (handoff/chatgpt-primary-statistics-acquisition-20261219, commit 6d68061c).
Every returned value carries raw_file/sheet/cell. Units: source JPY_BILLION (SNA) -> returned in JPY trillion."""
import re, pandas as pd, os
_norm = lambda s: re.sub(r"[\s\u3000]+", "", str(s)).replace("(", "（").replace(")", "）")
class Obs:
    def __init__(self, extracted_dir): self.dir = extracted_dir; self._c = {}; self.log = []
    def df(self, f):
        if f not in self._c: self._c[f] = pd.read_csv(os.path.join(self.dir, f + ".csv"))
        return self._c[f]
    def get(self, key, f, sheet, sub, period=2024, basis="FY", nth=0, sector=None):
        d = self.df(f); d = d[(d.period.astype(str) == str(period)) & (d.period_basis == basis)]
        d = d[d.sheet.map(_norm) == _norm(sheet)] if sheet else d
        if sector is not None: d = d[d.sector.map(_norm) == _norm(sector)]
        m = d[d.item.map(_norm).str.contains(re.escape(_norm(sub)), regex=True)]
        if len(m) <= nth: raise KeyError(f"{key}: {f}/{sheet}/{sub} not found")
        r = m.iloc[nth]; v = float(r.value) / 1000.0
        self.log.append(dict(key=key, value_trn=v, raw_file=r.raw_file, sheet=r.sheet, cell=r.cell, period=period, period_basis=basis, item=str(r["item"]).replace("\u3000", " ").strip(), status=r.status))
        return v
