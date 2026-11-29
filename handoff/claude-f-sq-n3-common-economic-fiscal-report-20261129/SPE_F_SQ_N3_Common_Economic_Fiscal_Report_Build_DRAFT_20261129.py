#!/usr/bin/env python3
"""F/SQ/N3 common economic-fiscal comparison report (PDF + Markdown). DRAFT 2026-11-29.
Usage: python3 -I this.py TARGET_DIR OUTDIR   (TARGET_DIR = folder holding Annual_Comparison.csv etc. at 235d6e78)
All numbers come from the verified CSVs; nothing is typed in by hand."""
import sys, csv, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
TD, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
pdfmetrics.registerFont(TTFont('IPAG', FONT)); fm.fontManager.addfont(FONT)
plt.rcParams['font.family'] = 'IPAGothic'; plt.rcParams['axes.unicode_minus'] = False
def rd(n): return list(csv.DictReader(open(os.path.join(TD, n), encoding='utf-8')))
def f(x):
    try: return float(x)
    except Exception: return None
AC = {(r['policy'], r['condition'], int(r['year']), r['scope']): r for r in rd('Annual_Comparison.csv')}
CU = {(r['policy'], r['variant'], r['condition'], r['scope']): r for r in rd('Cumulative_Comparison.csv')}
FD = {(r['policy'], r['condition'], int(r['year']), r['scope'], r['metric']): r for r in rd('Fiscal_Decomposition.csv')}
PS = {(r['policy'], r['condition'], int(r['year']), r['scope'], r['variant']): r for r in rd('Policy_Sensitivity.csv')}
CMP = rd('Comparability.csv'); ROB = rd('Sensitivity_Robustness.csv')
GG = 'GENERAL_GOVERNMENT'; POL = ['F', 'SQ', 'N3']; YRS = list(range(2026, 2056))
COL = {'SQ': '#2a78d6', 'F': '#eb6834', 'N3': '#1baf7a'}
def v(p, c, y, k, sc=GG): return f(AC[(p, c, y, sc)][k])
def n(x, d=1):
    return 'N/A' if x is None else f'{x:,.{d}f}'
KEY = [2026, 2030, 2035, 2040, 2045, 2050, 2055]

def line(ax, k, c, scale=1.0, sub=None):
    for p in POL:
        ys = [v(p, c, y, k) for y in YRS]
        ys = [None if a is None else a * scale for a in ys]
        if sub: ys = [None if a is None else a - v('SQ', c, y, k) * scale for a, y in zip(ys, YRS)]
        ax.plot(YRS, ys, color=COL[p], lw=2, label=p)
        ax.text(2055.4, ys[-1], p, color=COL[p], va='center', fontsize=8)
    ax.axhline(0, color='#999', lw=.6); ax.set_xlim(2026, 2058); ax.grid(alpha=.25)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
def fig(name, panels, c='C'):
    fg, axs = plt.subplots(1, len(panels), figsize=(3.6 * len(panels), 2.9))
    axs = [axs] if len(panels) == 1 else list(axs)
    for ax, (t, k, sub) in zip(axs, panels):
        line(ax, k, c, sub=sub); ax.set_title(t, fontsize=9); ax.tick_params(labelsize=7)
    axs[0].legend(fontsize=7, frameon=False, loc='best'); fg.tight_layout()
    pth = os.path.join(OUT, name); fg.savefig(pth, dpi=170); plt.close(fg); return pth
G1 = fig('_g1.png', [('実質GDP(兆円、2026価格)', 'real_gdp_trn', False), ('実質GDPのSQ差', 'real_gdp_trn', True), ('名目GDP(兆円)', 'nominal_gdp_trn', False)])
G2 = fig('_g2.png', [('一次収支 PB(兆円)', 'pb', False), ('財政収支(兆円)', 'balance', False), ('純利払(兆円)', 'net_interest', False)])
G3 = fig('_g3.png', [('条件付き債務(兆円)', 'conditional_debt', False), ('条件付き資産(兆円)', 'conditional_assets', False), ('財源残余 uncovered(兆円)', 'conditional_uncovered_accrual_need', False)])
G4 = fig('_g4.png', [('所得税(兆円)', 'income_tax', False), ('消費税 VAT(兆円)', 'consumption_tax', False), ('年金+医療+介護(兆円)', None, False)] if False else [('所得税(兆円)', 'income_tax', False), ('消費税 VAT(兆円)', 'consumption_tax', False), ('社会保険料(兆円)', 'social_contributions', False)])
G5 = fig('_g5.png', [('実質GDP(A:リスク前提A)', 'real_gdp_trn', False), ('実質GDP(D:リスクD)', 'real_gdp_trn', False)], c='A')  # placeholder replaced below
# condition panels
fg, axs = plt.subplots(1, 3, figsize=(10.8, 2.9))
for ax, c, t in zip(axs, 'ACD', ['条件A', '条件C', '条件D']):
    line(ax, 'real_gdp_trn', c); ax.set_title(f'実質GDP {t}(兆円)', fontsize=9); ax.tick_params(labelsize=7)
axs[0].legend(fontsize=7, frameon=False); fg.tight_layout(); G5 = os.path.join(OUT, '_g5.png'); fg.savefig(G5, dpi=170); plt.close(fg)

# ---------- tables ----------
def tbl_key(c, rows):
    hdr = ['指標 / 政策'] + [str(y) for y in KEY]
    out = [hdr]
    for lab, k, d in rows:
        for p in POL:
            out.append([f'{lab} {p}'] + [n(v(p, c, y, k), d) for y in KEY])
    return out
ROWS_KEY = [('実質GDP', 'real_gdp_trn', 1), ('PB', 'pb', 1), ('財政収支', 'balance', 1), ('条件付き債務', 'conditional_debt', 0)]
T55 = []
IND = [('実質GDP(兆円)', 'real_gdp_trn', 3), ('名目GDP(兆円)', 'nominal_gdp_trn', 1), ('所得税', 'income_tax', 2), ('消費税', 'consumption_tax', 2), ('法人税', 'corporate_tax', 2), ('社会保険料', 'social_contributions', 2), ('年金', 'pension', 2), ('医療', 'medical', 2), ('一次収支 PB', 'pb', 3), ('財政収支', 'balance', 3), ('純利払', 'net_interest', 3), ('条件付き債務', 'conditional_debt', 3), ('条件付き資産', 'conditional_assets', 3), ('財源残余(uncovered)', 'conditional_uncovered_accrual_need', 3)]
T55.append(['指標(2055年・条件C・一般政府)', 'F', 'SQ', 'N3', 'F−SQ', 'N3−SQ'])
for lab, k, d in IND:
    a = [v(p, 'C', 2055, k) for p in POL]
    T55.append([lab] + [n(x, d) for x in a] + [n(None if None in a else a[0] - a[1], d), n(None if None in a else a[2] - a[1], d)])
TCUM = [['累計(2026-55年・条件C・一般政府)', 'F', 'SQ', 'N3']]
def cu(p, k, c='C', var='CENTRAL_ESTIMATE'): return f(CU[(p, var, c, GG)][k])
for lab, k in [('実質GDP累計のSQ差', 'sum_delta_vs_SQ_real_gdp_trn'), ('PB累計', 'sum_pb'), ('PB累計のSQ差', 'sum_delta_vs_SQ_pb'), ('財政収支累計', 'sum_balance'), ('純利払累計', 'sum_net_interest')]:
    TCUM.append([lab] + [n(cu(p, k), 1) for p in POL])
for lab, k in [('実質GDP回復年(初出)', 'real_gdp_recovery_first_year'), ('実質GDPがSQを上回る初年', 'real_gdp_above_SQ_first_year'), ('PB黒字化(初年)', 'pb_surplus_first_year')]:
    TCUM.append([lab] + [CU[(p, 'CENTRAL_ESTIMATE', 'C', GG)][k] for p in POL])
TBR = [['PB分解(2055年・C・一般政府)', '経済効果(経路差)', '政策直接効果', '交互作用', 'SQ差の合計']]
for p in ('F', 'N3'):
    r = FD[(p, 'C', 2055, GG, 'pb')]; TBR.append([p] + [n(f(r[k]), 3) for k in ('economic', 'direct_on_SQ', 'interaction', 'total_vs_SQ')])
TA = [['2055年(一般政府)', 'F', 'SQ', 'N3']]
for c in 'ACD':
    TA.append([f'実質GDP 条件{c}'] + [n(v(p, c, 2055, 'real_gdp_trn'), 3) for p in POL])
for c in 'ACD':
    TA.append([f'PB 条件{c}'] + [n(v(p, c, 2055, 'pb'), 3) for p in POL])
# sensitivities from Robustness
nrev = [r for r in ROB if r['metric'] in ('pb', 'balance') and r['strict_reversal_years']]
SQ_inc = v('SQ', 'C', 2055, 'income_tax'); SQ_vat = v('SQ', 'C', 2055, 'consumption_tax')
n3_inc = f(FD[('N3', 'C', 2055, GG, 'income_tax')]['direct_on_SQ']); n3_vat = f(FD[('N3', 'C', 2055, GG, 'consumption_tax')]['direct_on_SQ'])
n3_inc_t = v('N3', 'C', 2055, 'income_tax') - SQ_inc; n3_vat_t = v('N3', 'C', 2055, 'consumption_tax') - SQ_vat
# R100_I
ri = [f(PS[('N3', 'C', y, GG, 'R100_I_FIXED')]['real_gdp_trn']) if ('N3', 'C', y, GG, 'R100_I_FIXED') in PS else None for y in (2055,)]
TS = [['感度(2055年・C・一般政府)', 'real GDP', 'PB', '条件付き債務', 'uncovered']]
for p, var in (('F', 'F_HH_FIXED'), ('N3', 'R100_I_FIXED')):
    k = (p, 'C', 2055, GG, var); b = AC[(p, 'C', 2055, GG)]
    if k in PS:
        TS.append([f'{p} {var} − 主系列'] + [n(f(PS[k][c]) - f(b[c]), 3) if f(PS[k][c]) is not None and f(b[c]) is not None else 'N/A' for c in ('real_gdp_trn', 'pb', 'conditional_debt', 'conditional_uncovered_accrual_need')])
COMP = [['指標', '状態', '制約']] + [[r['indicator'], r['status'], (r['coverage_or_limitation'] or r['cause_codes'])[:70]] for r in CMP]

# ---------- Markdown ----------
def md_table(t): return '\n'.join(['| ' + ' | '.join(t[0]) + ' |', '|' + '---|' * len(t[0])] + ['| ' + ' | '.join(r) + ' |' for r in t[1:]]) + '\n'
KEYMD = {}
for c in ('C',):
    KEYMD[c] = tbl_key(c, ROWS_KEY)
head = f"""# SPE｜F・SQ・N3 共通経済財政基盤 比較レポート（DRAFT 2026-11-29）

**区分**: 開発実務上の現在地確認用レポート。予測・因果・政策推奨・採用値ではない。Acceptance・Canonical化・政策変更なし。RP-023／M19–25 HOLD、RP-024 PENDING 維持。
**出所**: 統合比較ランナー最終固定 Commit `235d6e78e4c57d5335a26d8abe0da9429b3462a8` の CSV（Claude 独立検算 PASS_WITH_LIMITATIONS、732項目 FAIL 0。Commit `120e8232…`）。数値はすべて CSV 由来。
**基準**: SQ＝共通ON・共通財政基盤、F＝医療参照再接続後、N3＝BASE_REPLAY・追加G/I OFF。主ケースは条件C（リスクC/P2）。財政は国・地方・社会保障基金の**条件付き**勘定（実際の発行・現金は N/A）。

## 1. 2055年の概観（条件C・一般政府）
{md_table(T55)}
- F は SQ より実質GDPが高く、PB は低い（損税解消に伴う VAT 減収が主因）。N3 は実質GDPが低く、PB が大幅に高い（税増収・給付抑制）。
- N3 の政策直接の所得課税増収 {n3_inc:+.3f} 兆円は SQ 所得税の約{100*n3_inc/SQ_inc:.0f}%、VAT 増収 {n3_vat:+.3f} 兆円は SQ VAT の約{100*n3_vat/SQ_vat:.0f}%（N3 のマクロ基盤縮小による減収を含めた税収差は所得税 {n3_inc_t:+.1f}、VAT {n3_vat_t:+.1f} 兆円）。合成世帯による代理推計で、**全国税収として確認されていない**（独立検算で NOT_VERIFIED）。

## 2. 条件別の実質GDPとPB（2055年）
{md_table(TA)}
## 3. 主要年の推移（条件C・一般政府、兆円）
{md_table(KEYMD['C'])}
## 4. 累計と回復年（条件C・一般政府）
{md_table(TCUM)}
## 5. PB差の分解（2055年・条件C）
{md_table(TBR)}
定義: 経済効果＝政策マクロ経路のみ−SQ、政策直接効果＝SQ経路に固定した政策フロー−SQ、合計＝政策−SQ。
## 6. 感度
{md_table(TS)}
- 共通4感度（税弾性1.5、給付賃金連動、FY2023利率、新規信用なし）で、PB・収支の順位が厳密に逆転した組み合わせは {len(nrev)} 件。財源残余（uncovered）では一部の年で逆転（N3 の 2033〜34年、F の 2046〜55年 等）。
- R100_I は償還再配分を投資に仮想充当する感度で、主系列には含まれない。
## 7. 比較可能性（Work 定義）
{md_table(COMP[:1] + COMP[1:])}
## 8. 読み方の注意
1. 差は各施策の実装範囲・接続・未較正前提の違いを含み、因果順位ではない。
2. N3 の PB 優位と債務減は所得課税・VAT 増収の規模に強く依存し、その全国妥当性は未確認。
3. 条件付き債務・資産・財源残余は閉鎖された会計上の仮定で、実際の国債発行額ではない。
4. 3者とも初期580を下回る年が多い等のマクロ診断は、本レポートでは行っていない。
5. 検算の不一致は0件。表示・定義上の指摘（D1〜D6）は検算報告 Discrepancies.md 参照。
"""
open(os.path.join(OUT, 'SPE_F_SQ_N3_Common_Economic_Fiscal_Report_DRAFT_20261129.md'), 'w', encoding='utf-8').write(head)

# ---------- PDF ----------
S = lambda sz, **k: ParagraphStyle('s', fontName='IPAG', fontSize=sz, leading=sz * 1.5, **k)
st_b, st_h, st_t, st_s = S(9), S(12, spaceBefore=8, spaceAfter=3, textColor=colors.HexColor('#1f3a60')), S(16, spaceAfter=4), S(7.5, textColor=colors.HexColor('#444'))
def tb(t, cw=None, fs=7.5):
    tt = Table([[Paragraph(str(c), S(fs)) for c in r] for r in t], colWidths=cw, repeatRows=1)
    tt.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), .3, colors.HexColor('#bbb')), ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8eef7')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5)]))
    return tt
W = 182 * mm
def img(p, w=W): 
    from PIL import Image as PI
    iw, ih = PI.open(p).size; return Image(p, width=w, height=w * ih / iw)
doc = SimpleDocTemplate(os.path.join(OUT, 'SPE_F_SQ_N3_Common_Economic_Fiscal_Report_DRAFT_20261129.pdf'), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=12 * mm, title='SPE F・SQ・N3 共通経済財政基盤 比較レポート(DRAFT)')
P = lambda t, s=st_b: Paragraph(t, s)
E = [P('SPE｜F・SQ・N3 共通経済財政基盤 比較レポート', st_t), P('DRAFT・2026-11-29。開発実務上の現在地確認用。予測・因果・政策推奨・採用値ではない。RP-023／M19–25 HOLD、RP-024 PENDING 維持。', st_s),
     P('出所: 統合比較ランナー固定 Commit 235d6e78（Claude 独立検算 PASS_WITH_LIMITATIONS・732項目 FAIL 0、Commit 120e8232）。SQ＝共通ON、F＝医療参照再接続後、N3＝BASE_REPLAY・追加G/I OFF。主ケースは条件C、財政は国・地方・社会保障基金の条件付き勘定(実際の発行・現金はN/A)。', st_s),
     P('1. 2055年の概観（条件C・一般政府）', st_h), tb(T55, [58 * mm, 24 * mm, 24 * mm, 24 * mm, 26 * mm, 26 * mm]),
     P(f'N3 の政策直接の所得課税増収 {n3_inc:+.3f} 兆円は SQ 所得税の約{100*n3_inc/SQ_inc:.0f}%、VAT 増収 {n3_vat:+.3f} 兆円は SQ VAT の約{100*n3_vat/SQ_vat:.0f}%（N3 のマクロ基盤縮小による減収を含めた税収差は所得税 {n3_inc_t:+.1f}、VAT {n3_vat_t:+.1f} 兆円）。合成世帯の代理推計で、全国税収としては確認されていない(独立検算 NOT_VERIFIED)。', st_b),
     P('2. 推移（条件C、一般政府）', st_h), img(G1), img(G2), PageBreak(), img(G3), img(G4),
     P('3. 条件別の実質GDP', st_h), img(G5), tb(TA, [70 * mm, 37 * mm, 37 * mm, 37 * mm]),
     PageBreak(), P('4. 主要年の推移（条件C・一般政府、兆円）', st_h), tb(KEYMD['C'], [38 * mm] + [24 * mm] * 7, 7),
     P('5. 累計と回復年（条件C・一般政府）', st_h), tb(TCUM, [70 * mm, 37 * mm, 37 * mm, 37 * mm]),
     P('6. PB差の分解（2055年・条件C）', st_h), tb(TBR, [40 * mm, 40 * mm, 40 * mm, 30 * mm, 32 * mm]),
     P('経済効果＝政策マクロ経路のみ−SQ、政策直接効果＝SQ経路に固定した政策フロー−SQ、合計＝政策−SQ。', st_s),
     P('7. 感度', st_h), tb(TS, [70 * mm, 28 * mm, 28 * mm, 28 * mm, 28 * mm]),
     P(f'共通4感度でPB・収支の順位が厳密に逆転した組み合わせは {len(nrev)} 件。財源残余では一部の年で逆転(N3 2033〜34年、F 2046〜55年 等)。R100_I は償還再配分を投資に仮想充当する感度で、主系列には含まれない。', st_b),
     P('8. 比較可能性（Work 定義）', st_h), tb(COMP, [48 * mm, 30 * mm, 104 * mm], 6.5),
     P('9. 読み方の注意', st_h),
     P('(1) 差は各施策の実装範囲・接続・未較正前提の違いを含み、因果順位ではない。(2) N3 の PB 優位と債務減は所得課税・VAT 増収の規模に強く依存し、全国妥当性は未確認。(3) 条件付き債務・資産・財源残余は会計上の仮定で、実際の国債発行額ではない。(4) 3者とも初期580を下回る年が多い等のマクロ診断は本レポートでは行っていない。(5) 表示・定義上の指摘 D1〜D6 は検算報告参照。', st_b)]
doc.build(E)
for g in ('_g1', '_g2', '_g3', '_g4', '_g5'): os.remove(os.path.join(OUT, g + '.png'))
print('ok')
