import csv
from decimal import Decimal
from pathlib import Path
import sys

INDICATORS = {
    'Volume_Measure_Annual.csv': ['gdp_nominal','real_gdp_constant_price',
                                  'market_consumption_nominal','market_volume_constant_price'],
    'Kernel_ON_Annual.csv': ['gdp_nominal','real_gdp','capacity','HH_disposable','DEP_HH',
                            'DEP_NFC','DEP_GOV','DEP_SS','DEP_FIN','DEP_ROW','gg_debt'],
    'Cash_Annual.csv': ['payables_close','dep_FIN','pay_ROW','memo_closure_residual'],
    'ROW_Funding.csv': ['issue','fin_issue','row_bond_face','principal_overdue','coupon_overdue'],
    'Credit_Annual.csv': ['dividends_payable_close','dividends_paid'],

}


def collect(root):
    for filename, fields in INDICATORS.items():
        path = root/filename
        if not path.exists():
            continue
        for row in csv.DictReader(path.open()):
            for field in fields:
                if row.get(field):
                    yield (filename,row['year'],field),row[field]


def write(native, browser, output):
    a,b = dict(collect(native)),dict(collect(browser))
    with output.open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['file','year','column','native','browser','delta_browser_minus_native'])
        for key in sorted(a.keys() | b.keys()):
            x,y=a.get(key,''),b.get(key,'')
            writer.writerow([*key,x,y,Decimal(y)-Decimal(x) if x and y else ''])


if __name__ == '__main__':
    write(*(Path(arg) for arg in sys.argv[1:]))
