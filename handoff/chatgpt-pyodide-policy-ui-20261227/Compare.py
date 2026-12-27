"""Compare emitted CSVs column by column and verify upstream byte receipts."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import hashlib
from itertools import zip_longest
import json
from pathlib import Path


def numeric(value):
    try:
        result = Decimal(value)
        return result if result.is_finite() else None
    except (InvalidOperation, TypeError):
        return None


def compare_csv(left, right, cells):
    with left.open(newline='') as a, right.open(newline='') as b:
        table_a, table_b = csv.DictReader(a), csv.DictReader(b)
        fields_a, fields_b = table_a.fieldnames or [], table_b.fieldnames or []
        fields = dict.fromkeys(fields_a + fields_b)
        columns = {name:[name in fields_a, name in fields_b, 0, 0, 0, 0,
                         Decimal(0), Decimal(0), '', '', ''] for name in fields}
        rows_a = rows_b = 0
        for row_number, (x, y) in enumerate(zip_longest(table_a, table_b), 1):
            rows_a += x is not None
            rows_b += y is not None
            for name, data in columns.items():
                left_value, right_value = (x or {}).get(name), (y or {}).get(name)
                if left_value == right_value and left_value is not None:
                    continue
                delta = ''
                if left_value is None or right_value is None or (left_value == '') != (right_value == ''):
                    data[2] += 1
                    status = 'absent' if left_value is None or right_value is None else 'blank'
                else:
                    na, nb = numeric(left_value), numeric(right_value)
                    if na is None or nb is None:
                        data[3] += 1
                        status = 'text'
                    else:
                        delta = nb-na
                        data[4] += 1
                        data[5] += delta == 0
                        status = 'numeric_format' if delta == 0 else 'numeric'
                        distance = abs(delta)
                        data[7] = max(data[7], distance/max(abs(na),abs(nb),Decimal('1e-30')))
                        if distance > data[6]:
                            data[6:] = [distance, data[7], row_number, left_value, right_value]
                cells.writerow([left.name,row_number,name,status,left_value,right_value,delta])
    return rows_a, rows_b, columns


def run(native, browser, fixed_hashes, out, case):
    out.mkdir(parents=True, exist_ok=True)
    fixed = {row['file']: row for row in csv.DictReader(fixed_hashes.open())
             if row['tag'] == case}
    files = sorted(set(fixed) | {p.name for p in browser.glob('*.csv')})
    with ((out/'File_Comparison.csv').open('w', newline='') as f,
          (out/'Column_Differences.csv').open('w', newline='') as c,
          (out/'Cell_Differences.csv').open('w', newline='') as d):
        fw, cw, dw = csv.writer(f), csv.writer(c), csv.writer(d)
        dw.writerow(['file','data_row','column','classification','native','browser','browser_minus_native'])
        fw.writerow(['file','fixed_bytes','fixed_sha256','native_bytes','native_sha256','browser_bytes',
                     'browser_sha256','native_matches_fixed','browser_matches_native','native_rows','browser_rows'])
        cw.writerow(['file','column','native_has_column','browser_has_column','missing_cells','text_mismatch',
                     'numeric_text_differences','numeric_equal','max_abs','max_rel','max_abs_row','native_value','browser_value'])
        for name in files:
            a, b = native/name, browser/name
            target = fixed.get(name,{})
            def identity(path):
                if not path.is_file():
                    return '', ''
                with path.open('rb') as stream:
                    return path.stat().st_size, hashlib.file_digest(stream,'sha256').hexdigest()
            ai, bi = identity(a), identity(b)
            rows = ('','')
            if a.is_file() and b.is_file() and name.endswith('.csv'):
                count_a, count_b, columns = compare_csv(a,b,dw)
                rows = (count_a,count_b)
                for column, values in columns.items():
                    cw.writerow([name,column,*values])
            fw.writerow([name,target.get('bytes',''),target.get('sha256',''),*ai,*bi,
                         ai[1] == target.get('sha256') and str(ai[0]) == target.get('bytes'),
                         bool(ai[1]) and ai == bi,*rows])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native','browser','fixed_hashes','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--case',required=True)
    args = parser.parse_args()
    run(args.native,args.browser,args.fixed_hashes,args.out,args.case)
