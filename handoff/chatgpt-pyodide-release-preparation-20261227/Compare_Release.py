"""Compare native and browser outputs while retaining row-count and trial-branch differences."""
import argparse
import ast
import csv
from decimal import Decimal, InvalidOperation
import hashlib
from itertools import zip_longest
import json
import re
from pathlib import Path

JOURNALS = {
    'Government_Bond_Entries.csv': ('year sector instrument side', 'delta'),
    'ROW_Capacity_Transactions.csv': ('year stage payer payee item vintage source', 'accrued cash noncash'),
}


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value):
    try:
        value = Decimal(value)
    except (InvalidOperation, TypeError):
        return None
    return value if value.is_finite() else None


def serialized_difference(lhs, rhs):
    def parse(text):
        return ast.literal_eval(re.sub(r'np\.float64\(([-+0-9.eE]+)\)', r'\1', text))

    def difference(a, b):
        if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
            return max((difference(a[key], b[key]) for key in a), default=Decimal(0))
        if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            return max((difference(x, y) for x, y in zip(a, b)), default=Decimal(0))
        if type(a) in (float, int) and type(b) in (float, int):
            return abs(Decimal(str(a)) - Decimal(str(b)))
        if a != b:
            raise ValueError('different category or shape')
        return Decimal(0)

    return difference(parse(lhs), parse(rhs))


def compare(left, right, target):
    source = {path.name for path in left.glob('*.csv')}
    received = {path.name for path in right.glob('*.csv')}
    if not source or not received:
        raise ValueError('Both sides must have raw CSV outputs')
    target.mkdir(parents=True, exist_ok=True)
    identical = 0
    scalar_max = Decimal(0)
    structured = {('Iterations.csv', 'residual_vector'), ('SS_Trial_2040_2054.csv', 'gdp_nominal'),
                  ('Debt_Solver_2041.csv', 'guess'), ('Debt_Solver_2041.csv', 'target'),
                  ('Capacity_Choice.csv', 'bank_screen'), ('Equilibrium_Probe_2041.csv', 'map_delta')}
    structured_max = Decimal(0)
    unclassified = 0
    with (target / 'Files.csv').open('w', newline='') as stream, (target / 'Columns.csv').open('w', newline='') as cols:
        files, columns = csv.writer(stream), csv.writer(cols)
        files.writerow(['file', 'native_sha256', 'browser_sha256', 'native_rows', 'browser_rows', 'equal_bytes'])
        columns.writerow(['file', 'column', 'numeric_max_abs', 'numeric_difference_cells', 'other_difference_cells'])
        for name in sorted(source | received):
            a, b = left / name, right / name
            a_sha, b_sha = (digest(p) if p.is_file() else '' for p in (a, b))
            a_rows, b_rows = (rows(p) if p.is_file() else [] for p in (a, b))
            equal = a_sha == b_sha
            identical += equal
            files.writerow([name, a_sha, b_sha, len(a_rows), len(b_rows), equal])
            if equal:
                continue
            counts = {}
            for x, y in zip_longest(a_rows, b_rows, fillvalue={}):
                for col in x.keys() | y.keys():
                    lhs, rhs = x.get(col), y.get(col)
                    if lhs == rhs:
                        continue
                    item = counts.setdefault(col, [Decimal(0), 0, 0])
                    na, nb = number(lhs), number(rhs)
                    if na is None or nb is None:
                        if (name, col) in structured and lhs and rhs:
                            try:
                                delta = serialized_difference(lhs, rhs)
                            except (ValueError, SyntaxError):
                                pass
                            else:
                                item[0] = max(item[0], delta)
                                structured_max = max(structured_max, delta)
                                item[1] += 1
                                continue
                        item[2] += 1
                        unclassified += 1
                    else:
                        delta = abs(na - nb)
                        item[0] = max(item[0], delta)
                        if name not in JOURNALS:
                            scalar_max = max(scalar_max, delta)
                        item[1] += 1
            for col, item in sorted(counts.items()):
                columns.writerow([name, col, *item])

    def aggregate(path, keys, values):
        out = {}
        for row in rows(path):
            key = tuple(row[k] for k in keys)
            sums = out.setdefault(key, [Decimal(0)] * len(values))
            for i, value in enumerate(values):
                sums[i] += Decimal(row[value] or '0')
        return out

    journals = {}
    with (target / 'Keyed_Journals.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['file', 'key', 'column', 'native', 'browser'])
        for name, (keys, values) in JOURNALS.items():
            a, b = (aggregate(folder / name, keys.split(), values.split()) for folder in (left, right))
            largest = largest_unpaired = Decimal(0)
            zeros = [Decimal(0)] * len(values.split())
            for key in sorted(a.keys() | b.keys()):
                for col, x, y in zip(values.split(), a.get(key, zeros), b.get(key, zeros), strict=True):
                    largest = max(largest, abs(x - y))
                    if key not in a or key not in b:
                        largest_unpaired = max(largest_unpaired, abs(x - y))
                    if x != y or key not in a or key not in b:
                        writer.writerow([name, json.dumps(key), col, x, y])
            journals[name] = {
                'native_rows': len(rows(left / name)), 'browser_rows': len(rows(right / name)),
                'max_abs_by_key': str(largest), 'max_unpaired_key_value': str(largest_unpaired),
            }
    trial_keys = [tuple((r['year'], r['iteration'], r['branch']) for r in rows(d / 'Iterations.csv')) for d in (left, right)]
    def annual_delta(name, field):
        data = [{r['year']: r[field] for r in rows(d / name)} for d in (left, right)]
        if data[0].keys() != data[1].keys():
            raise ValueError(f'Year mismatch for {name}')
        differences = []
        for year, value in data[0].items():
            other = data[1][year]
            if value == other == '':
                continue
            if number(value) is None or number(other) is None:
                raise ValueError(f'Numeric or availability mismatch for {name}, {field}, {year}')
            differences.append(abs(Decimal(value) - Decimal(other)))
        return str(max(differences))
    summary = {
        'native_files': len(source), 'browser_files': len(received), 'identical_files': identical,
        'scalar_max_abs_excluding_two_journals': str(scalar_max),
        'serialized_numeric_max_abs': str(structured_max),
        'other_row_position_cell_differences': unclassified,
        'native_only': sorted(source - received), 'browser_only': sorted(received - source),
        'iteration_keys_equal': trial_keys[0] == trial_keys[1],
        'trial_count': [len(k) for k in trial_keys],
        'max_real_gdp_delta_trn': annual_delta('Volume_Measure_Annual.csv', 'real_gdp_constant_price'),
        'max_household_income_delta_trn': annual_delta('Kernel_ON_Annual.csv', 'HH_disposable'),
        'max_government_debt_delta_trn': annual_delta('Kernel_ON_Annual.csv', 'gg_debt'),
        'max_premium_relief_delta_trn': annual_delta('SS_Burden_Annual.csv', 'relief'),
        'journals': journals,
    }
    (target / 'Summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native', 'browser', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.native, args.browser, args.output), indent=2))
