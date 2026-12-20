# Interface｜外部決済経路API（Work向け最小接続）

モジュール `Code/ext_settle.py`（標準ライブラリのみ、純関数、I/Oなし）。単位は兆円（名目）。

## 経路関数
| 関数 | 資金源 | 相手勘定 | 上限 |
|---|---|---|---|
| `settle_deposit(due, payer_dep, cap)` | 払手のJPY預金 | 受取側JPY預金 | min(due, 預金, cap) |
| `settle_fx(due_jpy, rate, payer_units, cap_jpy)` | 払手の外貨保有（通貨単位） | 受取側外貨保有 | 保有単位×取引日レート |
| `settle_bank_purchase(due, fin, params, cap)` | FIN資本・流動性余力（診断） | FINの対ROW請求＋顧客預金L:DEP | 資本余力、流動性余力/(leak+liq_min)、cap |
| `settle_investor_funded(due, investor_dep, cap, floor)` | 国内投資家の既存預金（診断） | 投資家の対ROW金融請求 | min(due, cap, 預金−floor) |
| `offset`, `recover_old`, `classify_trade_credit`, `reinvest_noncash`, `revalue`, `bop_reconcile` | — | — | 各docstring |

年次: `settle_year(accounts, claims, routes=(), params)`。`routes=()`はOFF（厳密に無変更）。`Session(accounts).trial(year, claims, routes, params)` → `commit` ／ `discard`。同年の重複`commit`は`RuntimeError`。口座は`(holder, "A:..."|"L:...")`、保存則は A−L。

## Work側の最小接続点（提案のみ、未承認）
1. ROWからNFCへの比例決済の直後に`settle_year`を呼び、`unpaid`を現行どおり相手付き未払に繰り越す（フラグ`SPE_EXT_ROUTES`、既定OFF）。
2. 投資家型は家計預金の取崩しを`HH_fund`・現金資源へ、銀行買取型はFINの預金・対ROW請求・準備（leakメモ）へ接続。
3. 評価変動は取引と別列、再投資は持分のみ。自動BOP補完フラグは0のまま。

## Work再計算の候補（提案のみ・未承認・目標値なし）
R-E1 投資家型のみ、R-E2 銀行買取型のみ、R-E3 両者の上限共有。いずれもR2固定入力で、家計消費関数への波及を内生で見るのが目的。結果をGDP・延滞の改善として採否判断に用いない。
