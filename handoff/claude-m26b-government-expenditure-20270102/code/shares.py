"""FY2024 shares used to split the unidentified government outlay.  Sources: pinned SNA 2024 GFS workbook
(commit 747273674, national fiscal closure package) and the pinned primary-statistics extraction (commit 6d68061c,
capital accounts 2024c1..c5).  Values are trillion yen, central + local government, fiscal 2024."""
import pandas as pd

from gfs import rows

EXTRACT = '/home/claude/h6/st/workspace/handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted'
CENTRAL_LOCAL = (0, 1)


def gfs_rows():
    table = {n: v for n, _, v in rows()}
    labels = {n: l for n, l, _ in rows()}

    def take(n, starts):
        if not labels[n].startswith(starts):
            raise ValueError((n, labels[n], starts))
        return sum(table[n][i] or 0. for i in CENTRAL_LOCAL), n

    return dict(
        sa_cash=take(122, '2721'), sa_kind=take(123, '2722'), emp_related=take(124, '273'),
        subsidies=take(99, '25 '), abroad_foreign=take(108, '261 '), abroad_intl=take(111, '262 '),
        rent=take(132, '2814'), current_nec=take(135, '2821'), capital_nec=take(136, '2822'),
        insurance=take(137, '283'), social_benefits=take(117, '27 '))


def sector_capital():
    out = {}
    for sector, code, receive, land in (('NFC', 'c1', '資本移転等（受取）', '土地の購入（純）'),
                                        ('FIN', 'c2', '資本移転（受取）', '土地の購入（純）'),
                                        ('HH', 'c4', '資本移転（受取）', '土地の購入（純）'),
                                        ('NPISH', 'c5', '資本移転（受取）', '土地の購入（純）')):
        d = pd.read_csv(f'{EXTRACT}/2024{code}_jp.csv')
        d = d[(d.period.astype(str) == '2024') & (d.period_basis == 'FY') & d.sheet.astype(str).str.contains('資本')]
        pick = {}
        for name, key in (('capital_received', receive), ('land_net_purchase', land)):
            m = d[d['item'].astype(str).str.contains(key, regex=False)]
            r = m.iloc[0]
            pick[name] = float(r.value) / 1000.
            pick[name + '_source'] = f"{r.raw_file}:{r.sheet}!{r.cell}"
        out[sector] = pick
    return out


if __name__ == '__main__':
    for k, v in gfs_rows().items():
        print(k, round(v[0], 4), 'row', v[1])
    for k, v in sector_capital().items():
        print(k, v)
