#!/usr/bin/env python3
"""report_tables.py <data dir>: the tables of Report.md, printed from the comparison data (no calculation by hand)."""
import csv
import sys
from pathlib import Path

D = Path(sys.argv[1])
S = {(r['generation'], r['case'], r['indicator']): r for r in csv.DictReader(open(D / 'Summary_2055_and_Sums.csv'))}
T = {(r['step'], r['case'], r['indicator']): r for r in csv.DictReader(open(D / 'Diagnostic_Steps.csv'))}
NAME = {'DF_M05': '複合・−0.5%', 'DF_ZERO': '複合・0%', 'DFC_M05': '平穏・−0.5%', 'DFC_ZERO': '平穏・0%'}


def v(g, c, i, f='value_2055'):
    x = S[g, c, i][f]
    return float(x) if x else None


def table(title, ident, fmt='{:,.1f}', field='value_2055'):
    print('\n**%s**\n\n|条件・政策|v7.0|M-25|R|P|\n|---|---:|---:|---:|---:|' % title)
    for a in ('DF_M05', 'DF_ZERO', 'DFC_M05', 'DFC_ZERO'):
        for p in ('SQ', 'F', 'N3'):
            c = a + '_' + p
            print('|%s %s|%s|' % (NAME[a], p, '|'.join(fmt.format(v(g, c, ident, field)) for g in ('v70', 'm25', 'r', 'p'))))


table('実質GDP（固定価格、2055年度、兆円）', 'real_gdp')
table('実質可処分所得（消費者物価、2055年度、兆円）', 'disposable_income_cp')
table('政府債務（2055年度末、兆円）', 'government_debt', '{:,.0f}')
table('消費者物価（指数、2055年度）', 'consumer_price', '{:.2f}')
table('実質GDPの2027〜2055年度累計（兆円）', 'real_gdp', '{:,.0f}', 'sum_2027_2055')

print('\n**R→Pの内訳（2055年度、複合・−0.5%）**\n')
print('|指標・政策|TAXREAL＋DEFLHIST|価格調整速度0.26|WEDGE_SUPPLY|合計|\n|---|---:|---:|---:|---:|')
for ident, label in (('real_gdp', '実質GDP'), ('government_debt', '政府債務'), ('consumer_price', '消費者物価')):
    for p in ('SQ', 'F', 'N3'):
        c = 'DF_M05_' + p
        print('|%s %s|%s|' % (label, p, '|'.join('{:+,.2f}'.format(float(T[s, c, ident]['diff_2055']))
                                             for s in ('R→C', 'C→CK', 'CK→P', 'R→P'))))
print('\nK-R（0.26単独、TAXREAL・DEFLHISTなし）政府債務 DF_M05 SQ/F/N3:',
      [round(float(T['R→K', 'DF_M05_' + p, 'government_debt']['diff_2055']), 1) for p in ('SQ', 'F', 'N3') if ('R→K', 'DF_M05_' + p, 'government_debt') in T])
for g in ('v70', 'm25', 'r', 'p', 'k04'):
    cs = [c for (gg, c, i) in S if gg == g and i == 'real_gdp']
    tot = lambda i: sum(v(g, c, i, 'sum_2027_2055') for c in cs)
    print(g, len(cs), 'req %.3f appr %.3f exec %.3f repaid %.3f exp_wanted %.3f exp_delivered %.3f' % tuple(tot(i) for i in (
        'credit_request_nfc', 'credit_approved_nfc', 'credit_execution', 'credit_repaid_nfc',
        'investment_wanted_expansion', 'investment_delivered_expansion')))
