# F/SQ and N3/SQ real-GDP ratios across development stages, from delivered CSVs only (no new calculation). Python -I -B.
import pandas as pd, sys
H = sys.argv[1]; out = sys.argv[2]
rows = []
def add(stage, label, df, pol, ycol, cond):
    p = df.pivot_table(index='year', columns=pol, values=ycol)
    for y in (2030, 2037, 2042, 2055):
        if y in p.index and all(k in p.columns for k in ('SQ', 'F', 'N3')):
            rows.append(dict(stage=stage, case=label, condition=cond, year=y, SQ=p.loc[y, 'SQ'], F=p.loc[y, 'F'], N3=p.loc[y, 'N3'],
                             F_over_SQ=p.loc[y, 'F'] / p.loc[y, 'SQ'], N3_over_SQ=p.loc[y, 'N3'] / p.loc[y, 'SQ']))
o = pd.read_csv(f'{H}/claude-m24-ac-growth-sensitivity-20261225/Data/Old_M20_Annual_Results.csv')
for (c, p), g in o.groupby(['condition', 'path']):
    if p in ('NEGATIVE_M05', 'STAGNATION_0', 'BASE_1PCT'):
        add('S1 旧M20動学段(固定24ケース)', f'{c}_{p}', g, 'policy', 'real_gdp_trn', 'A/C×経路')
g = pd.read_csv(f'{H}/claude-current-model-structure-research-20261219/Results/GDP_Curve_Annual.csv')
for p, gg in g.groupby('path'): add('S2 M21現行構造調査(1219)', p, gg, 'policy', 'real_gdp_trn', p)
i = pd.read_csv(f'{H}/claude-integrated-policy-comparison-20261211/Results/Metrics_Annual.csv')
i = i[i.risk_case == 'BACKGROUND']
for (s, c, p), gg in i.groupby(['scenario', 'condition', 'path']):
    if p in ('NEGATIVE_M05',) : add('S0 統合政策比較(1211)', f'{s}_{c}_{p}', gg, 'policy', 'real_gdp_trn', f'{c}/{p}')
a = pd.read_csv(f'{H}/claude-m22-ac-sensitivity-20261225/Data/Annual_Comparison_M22_AC.csv')
for pr, gg in a.groupby('profile'): add('S3 M22基盤(A/C感度, 1225)', pr, gg, 'policy', 'gdp_real', pr)
m = pd.read_csv(f'{H}/claude-m22-cumulative-integration-20261225/Data/Annual_Comparison.csv')
m = m[m.case.isin(['IQ0', 'IF0', 'IN0'])]; add('S4 M22累積統合(全候補OFF, 1225)', 'C_−0.5%(IQ0/IF0/IN0)', m, 'policy', 'gdp_real', 'C_NEGATIVE_M05')
m5 = pd.read_csv(f'{H}/claude-m25-growth-law-comparison-20261225/Data/Annual_Comparison_M25.csv')
m5['g'] = m5.profile.str.split('_').str[1]; m5['law'] = m5.profile.str.split('_').str[2]
for (g, l), gg in m5.groupby(['g', 'law']):
    if l == 'OFF': add('S5 M25成長×LAW(1225)', f'g={g},LAW{l}', gg, 'policy', 'gdp_real', f'g={g}')
pd.DataFrame(rows).round(4).to_csv(out, index=False, lineterminator='\n'); print(len(rows))
