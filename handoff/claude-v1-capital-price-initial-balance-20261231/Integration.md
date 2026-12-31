# Plus Work 向け統合手順

## 基底と適用順

基底：674e8a07ee6ab3e20f254ca143af059f258f01b1 の実行用 `stages/`。

1. `CapitalPrice.py` を追加
2. `InitialAlign.py` を追加
3. `AgentYear.diff` を適用（上の2件の呼び出しと、F修正の呼び出し側）
4. `NativeDebtRoll.diff` を適用（F修正の記帳側）

3と4は組で適用する。`interim/` の版は途中固定で、F修正を含まないので使わない。

## スイッチ（すべて既定OFF）

| 環境変数 | 値 | 区分 |
|---|---|---|
| SPE_ALIGN_APC | MARKET | 採用候補（係数の適用範囲の修正） |
| SPE_ALIGN_IMPORT | APPLIED_BASE | 採用候補（同上） |
| SPE_CAPITAL_PRICE | COMMON_RELATIVE | 採用候補（相対趨勢と輸入ウエイトは未較正） |
| SPE_F_REPAY_FUNDABLE | LEDGER | 不具合修正の候補（規則に条件が1つ加わるためOwner判断） |
| SPE_CAPITAL_RELATIVE | ZERO | 診断専用 |
| SPE_CAPITAL_IMPORT | OFF | 診断専用 |
| SPE_REVIEW_CAPACITY_SCALE | 1.4 | 診断専用（先行のスイッチ） |

## 競合・互換

- 変更が入る箇所：AgentYear.py の家計消費の差込み、初期化（輸入係数）、F償還、投資価格の決定直後、年次行の出力。NativeDebtRoll.py の `post_redemption`。
- `SPE_CAPITAL_PRICE` は `SPE_INVESTMENT_PRICE=SNA_TREND` が前提。`SPE_INVEST_PRICE_LINK`（診断）とは併用不可（実行時に停止）。
- `SPE_RISK_INVEST_PRICE=SHOCK` の外部価格ショックは輸入価格側に入る。`SPE_STRUCT_PRICE` は国内物価 d を通じて入る（二重には掛けない）。
- Work の較正係数（SPE_STRUCT_PRICE=0.08、EXPORT_ELAST=0.198561、IMPORT_ELAST=0.266）との併用はSQで完走を確認（BOTH_WORKCOEF）。
- Work が基準年の消費性向・輸入係数を再較正する場合、`SPE_ALIGN_*` は二重補正になる。どちらか一方にする。較正の定義が「帰属家賃・政府人件費を含むか」を先に確認する。
- 較正の順序：先に資本財価格と基準の定義を決める。後から変えると、較正値が価格差を吸収する。

## 未達（統合担当が引き継ぐもの）

- 対外決済の閉合（N3の2058年度以降は使えない）
- 2030年代以降の需要超過、稼働率100%
- 2026年度固定行の作り直し
- 初期資本・減耗率の整合（初年度から純投資がマイナス）
- 部門別の資本財価格
- PI_GX_N3、PI_X1_N3 の非有限値停止
- 独立検算
