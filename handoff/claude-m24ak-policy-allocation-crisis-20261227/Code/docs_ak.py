"""Write Report.md for M24ak.  Tables are generated from the delivery's Data/ and Results/."""
from pathlib import Path

import pandas as pd

G = Path('/home/claude/spe/handoff')
P = G / 'claude-m24ak-policy-allocation-crisis-20261227'
AJ = G / 'claude-m24aj-crisis-finance-recovery-20261227'
A = pd.read_csv(P / 'Data/Annual_Comparison.csv')
AJA = pd.read_csv(AJ / 'Data/Annual_Comparison.csv')
C = pd.read_csv(P / 'Data/Contributions.csv')
T = pd.read_csv(P / 'Data/F_Allocation_Totals.csv')
N = pd.read_csv(P / 'Data/N3_Activation.csv').fillna('')
AL = pd.read_csv(P / 'Data/F_Allocation_Annual.csv')
CK = pd.read_csv(P / 'Results/Checks.csv')
UI = pd.read_csv(P / 'Results/UI_Checks.csv')
assert (CK.result == 'PASS').all() and (UI.result == 'PASS').all(), 'a check failed'
NAME = {'NONE': '平時', 'BG': '背景', 'TW': '台湾', 'NK': '南海', 'CP': '複合'}
POL = ('SQ', 'F', 'N3')


def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] +
                     ['| ' + ' | '.join(str(x) for x in r) + ' |' for r in rows])


def u(v, d=1):
    return f'{abs(v) if abs(v) < .5 * 10 ** -d else v:,.{d}f}'


def f(v, d=1):
    return f'{0.0 if abs(v) < .5 * 10 ** -d else v:+,.{d}f}'


def ann(s, v, p, frame=A):
    return frame[(frame.scenario == s) & (frame.variant == v) & (frame.policy == p)].set_index('year')


def con(s, p, v, m, col='cumulative_2027_2055'):
    return C[(C.scenario == s) & (C.policy == p) & (C.variant == v) & (C.metric == m)].iloc[0][col]


lv, cum = [], []
for s in NAME:
    for p in POL:
        a = ann(s, 'M', p)
        y = a.loc[2055]
        lv.append((f'{NAME[s]} {p}', u(y.real_gdp), u(y.nominal_gdp), u(y.consumption_volume), u(y.household_cash_income),
                   u(y.tax_total), u(y.government_debt, 0), u(y.government_net_debt, 0), u(y.government_unpaid, 0), u(y.fin_dividend_unpaid)))
        cum.append((f'{NAME[s]} {p}', u(a.real_gdp.sum(), 0), u(a.nominal_gdp.sum(), 0), u(a.consumption_volume.sum(), 0),
                    u(a.household_cash_income.sum(), 0), u(a.tax_total.sum(), 0), u(a.public_recon_delivered_real.sum()),
                    u(a.private_recon_delivered_real.sum()), u(a.recovery_backlog_real.max())))


def alloc_rows(v):
    out = []
    for s in NAME:
        x = T[(T.scenario == s) & (T.variant == v)]
        if not len(x):
            continue
        r = x.iloc[0]
        out.append((NAME[s], u(r.pool), u(r.planned_repayment), u(r.repayment_paid), u(r.planned_rebate), u(r.rebate_booked),
                    u(r.rebate_cash_paid + r.rebate_old_arrears_paid), u(r.rebate_claim_end), u(r.deferred_balance_end)))
    return out


AH = ['条件', '原資', '予定償還', '実行償還', '予定還元', '計上', '現金支払', '未払残', '繰延残']
ac = [(NAME[s], f(con(s, 'F', 'AC', 'household_cash_income'), 1), f(con(s, 'F', 'AC', 'consumption_volume')),
       f(con(s, 'F', 'AC', 'real_gdp')), f(con(s, 'F', 'AC', 'government_unpaid', 'y2055')), f(con(s, 'F', 'AC', 'government_debt', 'y2055')))
      for s in NAME]
acs = [(NAME[s] + ('（停止）' if v == 'ACS' else ''), T[(T.scenario == s) & (T.variant == v)].iloc[0].suspended_years,
        u(T[(T.scenario == s) & (T.variant == v)].iloc[0].deferred_balance_end), f(con(s, 'F', v, 'household_cash_income')),
        f(con(s, 'F', v, 'government_unpaid', 'y2055')), f(con(s, 'F', v, 'real_gdp'), 2))
       for s in ('TW', 'NK', 'CP') for v in ('ACS',)]


def span(text):
    if str(text) in ('', 'nan'):
        return 'なし'
    ys = [int(float(x)) for x in str(text).split(';')]
    out = [[ys[0], ys[0]]]
    for y in ys[1:]:
        if y == out[-1][1] + 1:
            out[-1][1] = y
        else:
            out.append([y, y])
    return '、'.join(str(a) if a == b else f'{a}–{b}' for a, b in out)


acs = [(NAME[s], span(r[1]), *r[2:]) for s, r in zip(('TW', 'NK', 'CP'), acs)]
fz = []
for s in ('TW', 'NK', 'CP'):
    for v, lab in (('FZ', '復旧中'), ('FZE', '翌年だけ')):
        n = N[(N.scenario == s) & (N.variant == v)].iloc[0]
        fz.append((f'{NAME[s]}・{lab}', f'{n.rate_2055 * 100:.0f}%', f(con(s, 'N3', v, 'consumption_volume')), f(con(s, 'N3', v, 'real_gdp')),
                   f(con(s, 'N3', v, 'government_debt', 'y2055'), 0), f(con(s, 'N3', v, 'government_unpaid', 'y2055'), 0)))
ps = []
for p in POL:
    k, lo = ann('CP', 'M', p), ann('CP', 'PS031', p)
    hk, hi = ann('CP', 'K', p, AJA), ann('CP', 'PS075', p, AJA)
    for lab, a, b in (('31%', lo, k), ('75%（M24aj）', hi, hk)):
        ps.append((f'{p}・{lab}', f((a.real_gdp - b.real_gdp).sum()), f((a.consumption_volume - b.consumption_volume).sum()),
                   f(a.government_debt.loc[2055] - b.government_debt.loc[2055], 0),
                   f(a.government_unpaid.loc[2055] - b.government_unpaid.loc[2055], 0)))

ac_t = T[T.variant == 'AC']
m_t = T[T.variant == 'M']
paid_share = ac_t.rebate_cash_paid.sum() / ac_t.rebate_booked.sum()
rng = lambda s, d=1: f'{u(s.min(), d)}〜{u(s.max(), d)}'
acv = lambda m, col='cumulative_2027_2055': pd.Series([con(s, 'F', 'AC', m, col) for s in NAME])

text = f"""# SPE M24ak｜F増収配分・危機時対応・復旧負担の限定接続（DRAFT・非正式）

状態：実装・30年実計算・自己検査まで完了。**独立検算は未了**。正式採用・承認ではない。数値の大小は政策の優劣を示さない。
依頼：`5b276b45e045644b1f5500a092fea1f5fce136d3`／比較元：M24aj `2aa1e96575d3ddc7dc542f056c4dfae9fd1df028`。金額は兆円（2055年は年額・年末残高、累計は2027–55年の単純合計）。

## 1. 結論

- **Fの50:50配分は接続したが、現金の範囲では1円も実行されない。** 2036–55年の予定は償還・還元が各 {rng(m_t.planned_repayment)} 兆円。Fの政府は手元現金が全年0のため、実行0。経済の数値はM24ajと全CSVで一致する（増えるのは配分台帳だけ）。
- **還元を政府の義務として計上する感度**では、家計の現金所得が累計 +{rng(acv('household_cash_income'))}、政府の未払（2055年）が +{rng(acv('government_unpaid', 'y2055'))}。還元の約{paid_share * 100:.0f}%は共通の支払順で年内に払われるが、その分ほかの政府支払が未払になる（2055年末の還元の未払残は{rng(ac_t.rebate_claim_end)}兆円）。増収が還元や償還の現金として残っていないことを意味する。
- **危機時の停止**（感度）は南海・複合で2036–2051年に働き、2055年末になお繰延が残る。
- **N3の消費税凍結**は「復旧中」なら南海・複合で大きく効くが、「イベント翌年だけ」は差がゼロ（その年はもともと引上げがない）。
- **復旧費の官民割合は較正できなかった。** 50:50を未較正のまま維持し、31%と75%を感度に置く。複合では政府の未払（SQ・F、2055年）が約−45〜+60兆円動く一方、実質GDPの累計差は±3兆円以内。
- **支払いの仕組み自体は動く。** 本線では一度も支払が出ないため、現金のあるN3の経路に仮の原資（年2兆円）を置いて、還元と償還が同じ現金を二度使わず実行されることを確かめた（政策値ではない）。

## 2. 接続した内容（今回の解釈。正式定義ではない）

| 項目 | 扱い |
|---|---|
| 原資 | 前年の広基化（医療・教育・住宅賃貸）の売上税−仕入控除のうち現金回収分。同じ取引で広基化がない場合との差（静学の反事実）。税率変更や景気による増収は含めない |
| 配分 | 2036年から。償還50%・還元50%。同じ原資年は1回だけ |
| 償還 | 満期を迎える国債を借り換えずに消す。手元現金と満期の範囲内。還元より先 |
| 還元 | 既存のNativeRebate（政府→家計）。「中間層」は家計が1部門で識別できず家計全体 |
| 実行できない分 | 本線（CASH）は請求権を作らず繰り越さない。ACCRUALは政府の義務＝家計の請求権 |
| 追加債務の完済 | 定義がないため、期間内は未完了として配分を続ける |
| 停止（感度） | 年初の未復旧が1e-8兆円超の年は配分を繰り延べ、再開後は1年に1原資年ずつ追加執行。停止するのは配分だけ（広基化・税率は変えない） |
| F以外 | SQ・N3では不活性（取引なし。出力はM24ajと一致） |

LAND（土地）の広基化は未接続のままで、原資に入らない。

## 3. F配分の予定と実績（2036–55年の累計・名目）

本線（現金の範囲）

{table(AH, alloc_rows('M'))}

義務計上（ACCRUAL）

{table(AH, alloc_rows('AC'))}

義務計上の寄与（本線との差）

{table(['条件', '家計現金所得 累計', '実質消費 累計', '実質GDP 累計', '政府未払 2055', '政府総債務 2055'], ac)}

## 4. 危機時の停止と延期

正式本文との照合：F §8.2は重大な危機時に配分を一時停止・延期できるとする。N3 §4.2は著しい経済悪化・重大危機時の凍結・延期、再評価後の再開、一括引上げをしないことを定め、具体的な発動基準・判定期間・再開条件は後続の制度設計とする。どちらも数値基準がないため、本線には危機を理由とする停止を入れず（N3は既存の成長条件のみ）、下の停止はすべて感度。N3の再開は1年に1段まで（検査C15）。

F：義務計上＋停止（差は義務計上との比較）

{table(['条件', '停止年', '繰延残 2055末', '家計現金所得 累計', '政府未払 2055', '実質GDP 累計'], acs)}

現金の範囲＋停止（CS）は、本線の実行額が0なので経済の数値は変わらず、繰延の記録だけが変わる。背景・平時は停止しない。

N3：消費税の凍結（差は本線との比較）

{table(['条件', '税率 2055', '実質消費 累計', '実質GDP 累計', '政府総債務 2055', '政府未払 2055'], fz)}

**発動基準の問題**：「未復旧がある」には重要性の下限がない。台湾N3では2034年の残り約350万円（3.5e-6兆円）で凍結が1年入り、上の台湾の差はそこから生じる。南海・複合のF停止も、末期は1億円未満の残りで続く。下限を決めないと停止年・再開年は定まらない。

## 5. 復旧費の官民負担

| 資料 | 示すもの | 使えない理由 |
|---|---|---|
| 内閣府 南海トラフ被害想定（2025年3月） https://www.bousai.go.jp/jishin/nankai/taisaku_wg_02/pdf/saidai_01.pdf | 資産被害のうち公共・準公共は約14–15%（基本・陸側の2ケースから算出） | 被害資産の所有区分で、復旧費の負担ではない |
| 内閣府 阪神・淡路の教訓情報 4-2-5 https://www.bousai.go.jp/kyoiku/kyokun/hanshin_awaji/download/pdf/4-2-5.pdf | 当初5年の復旧活動は民間5.3兆・公的2.4兆（林2005の引用）。公的約31% | 保険・公費助成を含む「負担」の定義がない。1災害 |
| 東日本大震災の直接被害（約16.9兆円）https://www5.cao.go.jp/j-j/cr/cr11/chr11020201.html と復興事業費（約32.9兆円）https://www.pref.iwate.jp/_res/projects/default_project/_page_/001/053/197/shiryou7_shinsaitaiou.pdf | 被害額と支出額は別の量 | 対象範囲がそろわず比率にできない |

本線は50:50（未較正）のまま。感度（複合。同じ条件の50%との差）：

{table(['政策・公費割合', '実質GDP 累計', '実質消費 累計', '政府総債務 2055', '政府未払 2055'], ps)}

## 6. 主な値（本線。全年は `Data/Annual_Comparison.csv`）

2055年

{table(['条件', '実質GDP', '名目GDP', '実質消費', '家計現金所得', '税収', '総債務', '純債務', '政府未払', '金融の未払配当'], lv)}

2027–55年の累計と復旧（実質）

{table(['条件', '実質GDP', '名目GDP', '実質消費', '家計現金所得', '税収', '復旧実行 公費', '復旧実行 民間', '未復旧の最大'], cum)}

## 7. 残るSTOP・未定義

- 「中間層」の識別（家計1部門）、「追加債務」の定義と完済条件
- 危機の発動・解除の数値基準（F配分、N3凍結）
- LAND広基化、F §9.3の超過税収基金（未接続のため §8.2 との重複は発生しない）
- 復旧費の官民割合、被災資本の所有、住宅・家計の復旧負担
- 金融部門の銀行・保険分離（今回対象外）

## 8. RP-024へ渡す政策判断事項（RP-024はPENDINGのまま）

1. 原資はあるが政府に現金がない年の扱い（失効・繰延・義務計上・他支出の調整）
2. 「中間層」と「追加債務」の定義
3. 重大な危機の発動・解除基準（重要性の下限を含む）。停止対象は配分だけか、税率変更・広基化も含むか
4. 停止した配分の扱いと再開後の執行の速さ
5. N3の凍結・延期の基準・期間・再開条件
6. 復旧費の官民分担の定義

## 9. 自己検査と途中の訂正

- 自己検査 {len(CK)}項目＋画面{len(UI)}項目はすべてPASS（`Results/`）。収束の許容1e-8、反復上限1800は変えていない。
- 途中で次を直した（`Logs/Failure_Log.md`）。①支払い機構の確認で既存の償還経路（M24q）が停止→`SPE_F_ALLOC`の内側で修正。②配分台帳の現金支払・未払残が0と記録されていた（取引名の違い）。③検算式が医療の広基化を落としていた。④停止の判定値を1e-9から1e-8へ（**結果を見た後の変更**。台湾が約1,300円の残りで停止していた。複合の停止も2052年までから2051年までに変わった）。最後に全44本を同じコードで回し直した。

## 10. 成果物

- 年次・寄与・台帳：`Data/`（`Annual_Comparison`、`Contributions`、`F_Allocation_Annual`、`N3_Rate_Annual`、`Recovery_Annual`）
- 比較画面：`UI/Comparison_M24ak_Standalone.html`
- 実装差分・設定・再現：`Code/Diff.patch`、`Config/`、`Reproduce.md`、`Independent_Verification.md`
"""
(P / 'Report.md').write_text(text, encoding='utf-8')
print(len(text))
