# Interface.md — 需要形成モデルの接続契約と置換境界（後続ネイティブ双方向統合向け）

機械可読版: `Data/Demand_Formation_Contract.json`（schema=spe-demand-formation-v1）。

## 1. 入力
- 観測基準: 前回納品 f8cd50ca の `Data/Baseline_Intake_2026.json`（Work `spe-agent-baseline-v1`）を不変で使用（複製しない）。本ビルドの期首は `Data/Opening_Balance_Sheet_BOJ2026Q1.csv`（Work統計6d68061c由来、セル追跡 `Opening_Build_Trace.csv`）。
- 固定実体経路（診断入力）: B12-12 SQ C−0.5 BACKGROUND の容量・デフレーター・納入率(delivery_ratio)・減耗・資本・財政。再解決しない。

## 2. 需要成分（名目、価格単位は共通の暗黙GDPデフレーター）
| 成分 | 列 | 段階 |
|---|---|---|
| 家計消費 | HH_C_desired → HH_C_financed → HH_consumption | 希望→財源(現金＋取崩し＋信用余地)→実現(供給上限) |
| 住宅投資 | HH_I_desired → HH_I_financed → HH_housing_inv | 同上（消費の後順位） |
| 事業投資 | F_repl_wanted, F_exp_wanted → F_fin_repl, F_fin_exp → F_delivered → I_firm | 希望→承認・資金調達→納入(×納入率)→実現。未納入は未払い |
| 政府購入 | G_np（運営購入）, ss_inkind_market（市場購入現物）, G_noncash_cfc（非現金） | 識別済み（SNA比率／固定財政）。現金給付は含まない |
| 公共投資・NPISH投資 | I_gg, I_npish | 観測比率×GDP |
| 輸出・輸入 | X, M | 外生観測比率／輸入含有率（現金支出基準） |
| 診断ギャップ | demand_gap_vs_fixed_gdp, RAT_scale, RAT_unrealised_* | GDP−支出側。閉じない |
資金制約: 家計 `HH_fund, HH_room, HH_floor, HH_repay, HH_borrow_plan`／企業 `F_IF, F_fund, F_room, F_floor, F_borrow_plan`。投資候補: `K_cand`（別列、GDP非反映）。

## 3. 置換対象旧式（Data/Replaced_Old_Core_Items.csv）
固定家計消費（consumption_real×デフレーター×観測家計比率）→家計行動／固定実現形成のセクター按分→企業・住宅・公共の別意思決定／UNID需要残差→識別されたG・X・M＋診断ギャップ／固定財政GG支出のUNID支払→購入のみ識別、残りはUNIDのまま。旧値は `C_hh_old_fixed`, `I_old_fixed` として比較用に併存。

## 4. 二重計上防止
維持更新と拡張は一つの投資フローとして一度だけ数える（K_cand・支出側・台帳capex一致を検査）／現物給付は家計現金所得・家計消費に入れずGにのみ入る／非現金GG・NPISH CFCは支払わずG・Cに含める／輸入はROWへ支払い支出側から一度だけ控除、輸出の輸入含有分は生産者がROWへ支払う／未納入・未実現は支払わない／試算は破棄時に台帳・行動状態・資本候補を復元。

## 5. 状態プロトコル
期首（台帳残高・行動状態）→当年所得（所得形成・再分配）→希望需要→資金制約→承認→供給実現→決済→繰越（期末残高、恒常所得、前年消費、期待成長、前年ギャップ）。`trial(t)` は全状態を深いコピーで保存し破棄で復元、`year(t)` が確定。後続ソルバーは反復ごとに必ず `trial()` を使い、収束後のみ `year()`（確定）を呼ぶ。本ビルドは収束を主張しない。

## 6. アダプタ
`extra_transfers(t, ctx) -> [Transfer(payer, payee, item, amount)]`、`behavior_overrides(t, ctx) -> dict`（行動パラメータの当年上書き）。共通側に政策固有の税率・給付式を置かない。当年開始時点で既知の取引は当年所得（家計は一時所得、NFCは内部資金）として意思決定に入る。

## 7. Workネイティブ統合への引き渡し点
- 一方向（native出力→本モデル）から双方向へ進める際は、本モデルが出す `HH_consumption, I_firm, HH_housing_inv, I_gg, X, M, G` を native の需要入力に、native の `GDP・デフレーター・財政` を本モデルの固定入力に置換する。置換するまで GDP は固定のまま。
- 後続Workが確認すべき点: 価格指数の分離、需要ギャップをどの主体が吸収するか（本ビルドはNFC収益）、納入率とキャパシティの内生化、固定財政の購入／移転分割。
