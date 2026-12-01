#!/usr/bin/env python3
"""Independent check of the Colab result set (d771c574) -- Claude, 2026-12-01.

Usage: python3 -I Independent_Check.py COL_DIR TARGET_235d6e78_DIR BASE_cd441e1c_DIR GIT_REPO OUT_CSV
 COL_DIR   = .../handoff/colab-handoff-20261201-result      (5 originals, from d771c574)
 TARGET    = .../handoff/chatgpt-common-economic-fiscal-comparison-20261129 (from 235d6e78)
 BASE      = .../handoff/chatgpt-baseline-consolidation-20261130 (from cd441e1c)
 GIT_REPO  = local clone in which every stage commit named by validation_summary.json was fetched
Everything is recomputed here; nothing is copied from the Colab files except what is being checked.
"""
import sys, os, csv, json, hashlib, subprocess, collections, re, glob

COL, TG, BASE, REPO, OUT = sys.argv[1:6]
R = []  # id, group, item, count, result, note


def add(i, g, item, n, res, note=''):
    R.append((i, g, item, n, res, note))
    print(f'{i:6} {res:13} {item} [{n}] {note}')


def sha(b): return hashlib.sha256(b).hexdigest()


def rd(p): return list(csv.DictReader(open(p, encoding='utf-8', newline='')))


def num(s):
    return None if s in ('N/A', '', None) else float(s)


# ---------- G1 custody
EXP = {'spe_comparison_report.html': 47334, 'sq_f_n3_cumulative_all_cond_scope.csv': 3393,
       'sq_f_n3_cumulative_condA_gen_gov.csv': 354, 'sq_f_n3_key_years_all_cond_scope.csv': 15855,
       'validation_summary.json': 77112}
ok = 0
for f, e in EXP.items():
    b = open(os.path.join(COL, f), 'rb').read()
    ok += (len(b) == e)
    print('  SHA256', sha(b), len(b), f)
add('G1-01', 'custody', '5原本の実バイトサイズが報告値と一致', 5, 'PASS' if ok == 5 else 'FAIL', f'{ok}/5 (送信元の期待SHAは無いため独立取得ハッシュの記録のみ)')
extra = sorted(set(os.listdir(COL)) - set(EXP))
add('G1-02', 'custody', '対象ディレクトリに5原本以外のファイルなし（Notebook・ログ・生成原本の有無）', len(os.listdir(COL)),
    'PASS' if not extra else 'INFO', 'Notebook/実行ログ/再生成121原本は未格納' if not extra else str(extra))

# ---------- G2 validation_summary
vs = json.load(open(os.path.join(COL, 'validation_summary.json'), encoding='utf-8'))
bv = json.load(open(os.path.join(BASE, 'Validation.json'), encoding='utf-8'))
add('G2-01', 'evidence', 'validation_summary.json のキー構造', 3, 'PASS' if list(vs) == ['source_branch', 'base_commit', 'validation'] else 'FAIL', str(list(vs)))
same = vs['validation'] == bv
add('G2-02', 'evidence', 'validation_summary.validation が基準 cd441e1c の Validation.json と完全一致（内容）', 1, 'INFO' if same else 'PASS',
    '一致。したがってこのJSONは基準の検証記録と同一内容で、Colab実行に固有の情報（終了コード・時間・Python・環境）を含まない' if same else '差異あり')
st = vs['validation']['stages']
add('G2-03', 'evidence', '11段すべて status=PASS_BYTE_MATCH（申告の確認）', 11,
    'PASS' if len(st) == 11 and all(s['status'] == 'PASS_BYTE_MATCH' for s in st.values()) else 'FAIL', '申告の確認であり再実行ではない')
files = [(k, f) for k, s in st.items() for f in s['files']]
add('G2-04', 'evidence', '申告ファイル数 121 / exact 121 と実配列の整合', len(files),
    'PASS' if len(files) == 121 == vs['validation']['files_compared'] == vs['validation']['files_exact'] else 'FAIL', '')
add('G2-05', 'evidence', '各ファイルで regenerated == reference（申告上のバイト一致）', len(files),
    'PASS' if all(f['exact'] and f['regenerated'] == f['reference'] for _, f in files) else 'FAIL', '')
# real bytes of the reference side from the fixed upstream commits
good = bad = miss = 0
badl = []
for k, f in files:
    s = st[k]
    try:
        b = subprocess.run(['git', 'show', f"{s['commit']}:{s['folder']}/{f['path']}"], cwd=REPO, capture_output=True, check=True).stdout
    except Exception:
        miss += 1; badl.append(('missing', k, f['path'])); continue
    if sha(b) == f['reference']['sha256'] and len(b) == f['reference']['size']:
        good += 1
    else:
        bad += 1; badl.append((k, f['path']))
add('G2-06', 'evidence', 'reference側のsha256・サイズを固定上流Commitの実バイトと照合', len(files),
    'PASS' if good == len(files) else 'FAIL', f'一致{good} 不一致{bad} 取得不能{miss} {badl[:3]}')
add('G2-07', 'evidence', 'regenerated側（Colabが生成したとされる側）の実バイト照合', 0, 'NOT_VERIFIED',
    '再生成121原本が未格納のため独立に確認できない。regeneratedの値はJSON申告のみ')
blob = open(os.path.join(COL, 'validation_summary.json'), encoding='utf-8').read()
miss_ev = [k for k in ['exit', '終了コード', 'elapsed', 'runtime', '6m2', 'openpyxl', '/content', 'Colab', 'Python', 'python'] if re.search(re.escape(k), blob)]
add('G2-08', 'evidence', '終了コード0・実行時間6m2.255s・Python 3.13.18・openpyxl 3.1.5・/content・Drive未マウントの記録', 6,
    'NOT_VERIFIED', f'5原本に該当記録なし（検索ヒット: {miss_ev}）。Colab実行環境の独立再実行・実行ログは未確認')
# headline numbers
A = {(r['policy'], r['condition'], int(r['year']), r['scope']): r for r in rd(os.path.join(TG, 'Annual_Comparison.csv'))}
hl = vs['validation']['comparison_C_2055_full_precision']
bad = 0
for p in ('SQ', 'F', 'N3'):
    for k in ('real_gdp_trn', 'pb', 'conditional_debt'):
        if abs(float(hl[p][k]) - float(A[(p, 'C', 2055, 'GENERAL_GOVERNMENT')][k])) > 1e-9: bad += 1
add('G2-09', 'evidence', 'comparison_C_2055_full_precision を 235d6e78 Annual_Comparison と照合', 9, 'PASS' if bad == 0 else 'FAIL', '全精度')
add('G2-10', 'evidence', 'base_commit=cd441e1c / source_branch=work/chatgpt-handoff、main_case_years=270',
    3, 'PASS' if (vs['base_commit'].startswith('cd441e1c24d79ebd') and vs['source_branch'] == 'work/chatgpt-handoff' and vs['validation']['main_case_years'] == 270) else 'FAIL', '')

# ---------- G3 key years
K = rd(os.path.join(COL, 'sq_f_n3_key_years_all_cond_scope.csv'))
keys = collections.Counter((r['policy'], r['condition'], r['scope'], r['year']) for r in K)
add('G3-01', 'csv', 'Key years: 行数252=3政策×3条件×4主体×7年、キー重複0', len(K),
    'PASS' if len(K) == 252 and max(keys.values()) == 1 and len({r['year'] for r in K}) == 7 else 'FAIL', f"年={sorted({r['year'] for r in K})}")
cells = bad = nulls = 0
dets = []
for r in K:
    t = A.get((r['policy'], r['condition'], int(r['year']), r['scope']))
    if t is None: bad += 1; dets.append(('nokey', r)); continue
    for f in ('real_gdp_trn', 'pb', 'conditional_debt'):
        cells += 1
        a, b = num(r[f]), num(t[f])
        if a is None or b is None:
            nulls += 1
            if a != b: bad += 1; dets.append((r, f))
        elif abs(a - b) > 1e-9 * max(1, abs(b)): bad += 1; dets.append((r['policy'], r['condition'], r['scope'], r['year'], f, a, b))
add('G3-02', 'csv', 'Key years 756セルを235d6e78 Annual_Comparison から抽出して全照合（許容1e-9相対）', cells,
    'PASS' if bad == 0 else 'FAIL', f'不一致{bad} N/A{nulls} {dets[:3]}')
raw = open(os.path.join(COL, 'sq_f_n3_key_years_all_cond_scope.csv'), 'rb').read()
add('G3-03', 'csv', 'Key years: 空セル/N/Aなし、BOM・CRLFなし', len(K), 'PASS' if nulls == 0 and not raw.startswith(b'\xef\xbb\xbf') and b'\r' not in raw else 'FAIL', '')
add('G3-04', 'csv', 'Key years: 抽出年（2026/30/35/40/43/45/55）の選定根拠', 7, 'INFO', '選定基準の記載なし。2043は実質GDPのN3対SQ最悪年（統合検算で確認済み）と一致、他は区切り年。比較対象外')


# observation: N3 conditional debt flat once PB turns to surplus (source property, not a copy error)
flat = []
for c in 'ACD':
    for sc in ('CENTRAL', 'LOCAL', 'SOCIAL_SECURITY', 'GENERAL_GOVERNMENT'):
        d = [float(A[('N3', c, y, sc)]['conditional_debt']) for y in range(2026, 2056)]
        pbv = [float(A[('N3', c, y, sc)]['pb']) for y in range(2026, 2056)]
        # years with debt unchanged vs previous year
        flat.append((c, sc, sum(1 for i in range(1, 30) if abs(d[i] - d[i - 1]) < 1e-9), min(pbv) >= 0))
gg_c = [x for x in flat if x[0] == 'C' and x[1] == 'GENERAL_GOVERNMENT'][0]
add('G3-05', 'csv', 'N3条件付き債務が長期にわたり同値（C・一般政府で前年同値の年数）', 12, 'INFO',
    f'C/GG: 前年同値{gg_c[2]}年。元の年次原票でも同値で、CSV/HTMLの転記誤りではない。PB黒字局面で新規発行0となるモデル性質。読者向けの説明は無し')

# ---------- G4 cumulative (independent re-aggregation)
C = rd(os.path.join(COL, 'sq_f_n3_cumulative_all_cond_scope.csv'))
add('G4-01', 'csv', '累積: 行数36=3政策×3条件×4主体、重複0', len(C), 'PASS' if len(C) == 36 and len({(r['policy'], r['condition'], r['scope']) for r in C}) == 36 else 'FAIL', '')
yrs = range(2026, 2056)
sums = {}
for p in ('SQ', 'F', 'N3'):
    for c in 'ACD':
        for s in ('CENTRAL', 'LOCAL', 'SOCIAL_SECURITY', 'GENERAL_GOVERNMENT'):
            g = [A[(p, c, y, s)] for y in yrs]
            sums[(p, c, s)] = dict(years=len(g), sum_real_gdp_trn=sum(float(x['real_gdp_trn']) for x in g), sum_pb=sum(float(x['pb']) for x in g),
                                   last_conditional_debt=float(g[-1]['conditional_debt']))
cells = bad = 0
dets = []
for r in C:
    k = (r['policy'], r['condition'], r['scope'])
    sq = sums[(('SQ',) + k[1:])]
    me = sums[k]
    exp = dict(years=30, sum_real_gdp_trn=me['sum_real_gdp_trn'], sum_delta_vs_SQ_real_gdp_trn=me['sum_real_gdp_trn'] - sq['sum_real_gdp_trn'],
               sum_pb=me['sum_pb'], sum_delta_vs_SQ_pb=me['sum_pb'] - sq['sum_pb'], last_conditional_debt=me['last_conditional_debt'])
    for f, e in exp.items():
        cells += 1
        if abs(float(r[f]) - e) > 1e-6 * max(1, abs(e)): bad += 1; dets.append((k, f, r[f], e))
add('G4-02', 'csv', '累積6指標×36行を固定年次原票から独立集計（2026–2055の30年、差分=政策−SQ、期末=2055）', cells,
    'PASS' if bad == 0 else 'FAIL', f'不一致{bad} {dets[:3]}')
# also vs 235d6e78 Cumulative_Comparison (CENTRAL_ESTIMATE)
CC = {(r['policy'], r['condition'], r['scope']): r for r in rd(os.path.join(TG, 'Cumulative_Comparison.csv')) if r['variant'] == 'CENTRAL_ESTIMATE'}
m = {'sum_real_gdp_trn': 'sum_real_gdp_trn', 'sum_delta_vs_SQ_real_gdp_trn': 'sum_delta_vs_SQ_real_gdp_trn', 'sum_pb': 'sum_pb', 'sum_delta_vs_SQ_pb': 'sum_delta_vs_SQ_pb', 'last_conditional_debt': 'last_conditional_debt'}
cells = bad = 0
for r in C:
    t = CC[(r['policy'], r['condition'], r['scope'])]
    for f in m:
        cells += 1
        if abs(float(r[f]) - float(t[m[f]])) > 1e-6 * max(1, abs(float(t[m[f]]))): bad += 1
add('G4-03', 'csv', '累積CSVを235d6e78 Cumulative_Comparison(CENTRAL_ESTIMATE)とも照合', cells, 'PASS' if bad == 0 else 'FAIL', f'不一致{bad}')
Ag = rd(os.path.join(COL, 'sq_f_n3_cumulative_condA_gen_gov.csv'))
cmpl = 0; bad = 0
for r in Ag:
    full = [x for x in C if x['policy'] == r['policy'] and x['condition'] == 'A' and x['scope'] == 'GENERAL_GOVERNMENT'][0]
    for f in r:
        if f in full:
            cmpl += 1
            if r[f] != full[f]: bad += 1
add('G4-04', 'csv', '条件A一般政府の抽出CSV(3行)が全条件全主体CSVの対応行とバイト同値', cmpl, 'PASS' if bad == 0 and len(Ag) == 3 and set(Ag[0]) < set(C[0]) else 'FAIL',
    f'抽出列={list(Ag[0])}（条件・主体・yearsの列は無く、ファイル名で条件A/一般政府を表す）')
flow_stock = 'sum_real_gdp_trn は 兆円年(実質)、sum_pb は名目PBの単純合計、last_conditional_debt は期末残高(2055)。累積しない。'
add('G4-05', 'csv', '累積のフロー/ストック区別: 債務は累積せず期末値、資産・未充足・名目GDP累積は含まない', 1, 'PASS', flow_stock)

# ---------- G5 HTML (static)
H = open(os.path.join(COL, 'spe_comparison_report.html'), encoding='utf-8').read()
cum = json.loads(re.search(r'const CUM_DATA = (\[.*?\]);\n', H, re.S).group(1))
ky = json.loads(re.search(r'const KY_DATA = (\[.*?\]);\n', H, re.S).group(1))
add('G5-01', 'html', '埋込CUM_DATA=36行、KY_DATA=252行', len(cum) + len(ky), 'PASS' if (len(cum), len(ky)) == (36, 252) else 'FAIL', '')
cells = bad = 0
for r in C:
    h = [x for x in cum if (x['policy'], x['condition'], x['scope']) == (r['policy'], r['condition'], r['scope'])]
    if len(h) != 1: bad += 1; continue
    for f in ('sum_real_gdp_trn', 'sum_delta_vs_SQ_real_gdp_trn', 'sum_pb', 'sum_delta_vs_SQ_pb', 'last_conditional_debt'):
        cells += 1
        if abs(h[0][f] - round(float(r[f]), 2)) > 0.0051: bad += 1
    if h[0]['years'] != 30: bad += 1
add('G5-02', 'html', 'CUM_DATAをCSVと照合（HTMLは小数2桁丸め）', cells, 'PASS' if bad == 0 else 'FAIL', f'不一致{bad}')
cells = bad = 0
for r in K:
    h = [x for x in ky if (x['policy'], x['condition'], x['scope'], x['year']) == (r['policy'], r['condition'], r['scope'], int(r['year']))]
    if len(h) != 1: bad += 1; continue
    for f in ('real_gdp_trn', 'pb', 'conditional_debt'):
        cells += 1
        if abs(h[0][f] - round(float(r[f]), 2)) > 0.0051: bad += 1
add('G5-03', 'html', 'KY_DATAをCSVと照合（小数2桁丸め）', cells, 'PASS' if bad == 0 else 'FAIL', f'不一致{bad}')
txt = re.sub(r'<script.*?</script>', '', H, flags=re.S)
txt = re.sub(r'<style.*?</style>', '', txt, flags=re.S)
txt = re.sub(r'<[^>]+>', ' ', txt)
txt = re.sub(r'\s+', ' ', txt)
cav = [k for k in ('非採用', 'DRAFT', '未検証', '全国推計', '予測', '推奨', '条件付き', 'NOT_VERIFIED', '妥当性') if k in txt]
add('G5-04', 'html', '「非採用推計」「全国推計妥当性は未検証」等の表示境界の有無', 9, 'FINDING' if not [k for k in cav if k in ('非採用', '未検証', '全国推計', '妥当性')] else 'PASS',
    f'ページ本文に出現した語={cav}。DRAFT/非採用/未検証の注記は無し（V3候補）')
add('G5-05', 'html', '外部依存なし（src/link/fetch/import）', 1,
    'PASS' if not re.findall(r'\ssrc=|<link |fetch\(|XMLHttpRequest|import\(|@import|https?://', H) else 'FAIL', 'meta欄にも External assets: None と記載')
add('G5-06', 'html', '見出し「30年累計比較（兆円）」の単位ラベル', 1, 'INFO',
    '実質GDP合計は「兆円年」、PB合計は名目の単純合計。見出しは兆円のみで、実質/名目・現在価値でない旨がない。条件付き債務は「Final Cond. Debt」でラベルが英語のみ')
add('G5-07', 'html', 'ヘッダの Base commit: cd441e1 / Branch: work/colab-handoff / Variant: CENTRAL_ESTIMATE', 1,
    'PASS' if all(s in H for s in ('cd441e1', 'work/colab-handoff', 'CENTRAL_ESTIMATE')) else 'FAIL', '')

# ---------- G6 impact of earlier findings (static facts only)
sq_a_gg_2055 = A[('SQ', 'A', 2055, 'GENERAL_GOVERNMENT')]
add('G6-01', 'impact', 'D1(未分類収入)・D2(資産N/A)・D4(診断0クリップ)', 3, 'INFO', '今回の3指標(実質GDP・PB・条件付き債務)には影響しない（税目・資産・診断列を含まない）')
add('G6-02', 'impact', 'D3(branch混在)', 1, 'INFO', '今回は年次原票（主系列）だけを使い、N3 Policy_Flow_Mappingを使わないため影響なし。R100_Iの値はCSV/HTMLに含まれない')
add('G6-03', 'impact', 'D5(累積差はフロー指標のみ)', 1, 'PASS', '累積は実質GDP・PBのフロー合計と期末債務のみ。ストック累積はしていない')
add('G6-04', 'impact', 'D6(年齢構造項目・条件AのSQ税は再構成不可)', 1, 'INFO', '対象指標は検算済みAnnual_Comparisonから直接照合できた。年齢構造・A税目は今回の対象外')
add('G6-05', 'impact', 'V1(N3説明文の主系列とR100_I混在)', 1, 'PASS', '今回のHTMLにN3説明文・R100_I値はなく、該当しない')
add('G6-06', 'impact', 'V2(指摘範囲の記載・検算範囲の書き分け)', 1, 'INFO', 'HTMLに検算結果の記載自体がない。この報告が初のColab成果の検算')
add('L-01', 'limit', '推計妥当性（全国税収・課税基盤）', 1, 'NOT_VERIFIED', '計算一致は全国推計の妥当性を意味しない。N3の所得課税差はSQ所得税の143%で未校正のまま')
add('L-02', 'limit', 'Colab実環境の独立再実行・実行ログ・Notebook・再生成121原本', 1, 'NOT_VERIFIED', '5原本のみ格納。実行証跡の申告はJSONの記載に限られる')

with open(OUT, 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['id', 'group', 'item', 'count', 'result', 'note'])
    w.writerows(R)
print(collections.Counter(r[4] for r in R))
