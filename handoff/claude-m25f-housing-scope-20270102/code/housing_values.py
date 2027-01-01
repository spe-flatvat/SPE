#!/usr/bin/env python3
"""Owner-occupied dwelling calibration values.  usage: housing_values.py 2024i5_jp.csv OUT_CSV
National-accounts rows are read from the extracted CSV; the other published values are hand transcriptions."""
import csv, hashlib, sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
rows = list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
sha = hashlib.sha256(raw).hexdigest()
out = []


def add(key, value, unit, kind, source):
    out.append(dict(key=key, value=value, unit=unit, kind=kind, source=source))


def sna(year, item):
    r = [r for r in rows if r['sheet'] == '暦年（１）' and r['period'] == year and r['item'] == item]
    assert len(r) == 1, (year, item, len(r))
    return float(r[0]['value']), 'SNA 2024 income account 2024i5_jp.csv sha256=%s cell %s' % (sha, r[0]['cell'])


cfc = {}
for y in ('2023', '2024'):
    gross, s1 = sna(y, '（１）営業余剰（持ち家）（総）')
    net, s2 = sna(y, '（１）営業余剰（持ち家）（純）')
    add('owner_surplus_gross_CY' + y, gross, 'JPY billion', 'published', s1)
    add('owner_surplus_net_CY' + y, net, 'JPY billion', 'published', s2)
    cfc[y] = round(gross - net, 1)
    add('owner_dwelling_CFC_CY' + y, cfc[y], 'JPY billion', 'computed', 'gross minus net')
STOCK = 'Cabinet Office stock release point_stock20260120.pdf (hand transcription, as in M-25f)'
add('dwellings_end2023', 513.6, 'JPY trillion', 'published', STOCK)
add('dwellings_end2024', 527.6, 'JPY trillion', 'published', STOCK)
MLIT18 = 'https://www.mlit.go.jp/jutakukentiku/house/content/001593809.pdf citing the 2018 Housing and Land Survey (hand transcription)'
add('floor_area_owner_2018', 3920, 'million m2', 'published', MLIT18)
add('floor_area_rented_2018', 892, 'million m2', 'published', MLIT18)
theta = 3920 / (3920 + 892)
add('theta_floor_area', round(theta, 4), 'ratio', 'computed (used as value share: assumption)', 'owner / (owner + rented)')
B24 = 'https://www.mlit.go.jp/report/press/content/kencha24.pdf (2024 new dwelling starts, hand transcription)'
for k, v in (('owner_built', 24728), ('built_for_sale', 19645), ('rental', 16102), ('company_housing', 404)):
    add('starts_floor_area_2024_' + k, v, 'thousand m2', 'published', B24)
add('starts_owner_share_upper', round((24728 + 19645) / (24728 + 19645 + 16102 + 404), 4), 'ratio',
    'computed (all built-for-sale counted as owner-occupied)', 'flow basis, not the stock')
H23 = 'Statistics Bureau 2023 Housing and Land Survey basic tabulation (dwellings)'
add('occupied_owner_dwellings_2023', 33876, 'thousand dwellings', 'published', H23)
add('occupied_rented_dwellings_2023', 19462, 'thousand dwellings', 'published', H23)
avg = (513.6 + 527.6) / 2
rate_all = cfc['2024'] / 1000 / avg
add('owner_CFC_over_all_dwellings_2024', round(rate_all, 6), 'rate', 'computed', 'owner CFC / average all-dwelling stock')
for t in (0.75, round(theta, 3), 0.90):
    add('owner_depreciation_rate_theta_%g' % t, round(rate_all / t, 5), 'rate', 'computed from assumed theta', 'CFC / (theta x average stock)')
with open(sys.argv[2], 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(out)
for r in out:
    print(r['key'], r['value'])
