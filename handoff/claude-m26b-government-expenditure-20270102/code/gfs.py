"""Pinned SNA 2024 GFS workbook: fiscal-2024 general government by level, in trillion yen.

Column layout as read by the project's own fiscal package (Run.py read_gfs): central, local, social security,
consolidation adjustment, general government at zero-based columns 151..155 for FY2024.
"""
import openpyxl

PATH = '/dev/shm/m26b/src/SNA2024_GFS.xlsx'


def rows(sheet='経常・資本取引'):
    wb = openpyxl.load_workbook(PATH, read_only=True, data_only=True)
    out = []
    for n, r in enumerate(wb[sheet].iter_rows(values_only=True), 1):
        label = str(r[0]).replace('\u3000', ' ').strip() if r and r[0] else ''
        vals = [x / 1000 if isinstance(x, (int, float)) else None for x in r[151:156]]
        out.append((n, label, vals))
    return out
