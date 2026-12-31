# 再現手順と統合手順

## 前提

- 前回版（commit afde6dba）の段階ディレクトリ（stage）と、m24_v1の実行部（Run_Cases.sh）、入力一式。
- 追加パッケージは不要です。

## 手順

1. 前回版のstageを別の場所に複製します。
2. 前回版と同じ成長・賃金パッチを適用した状態で、`python3 code/PriceWage_Patch.py <stage>/stages/bank_cb` を実行します。
3. config/*.txt がジョブ定義です。`code/run.sh <ジョブ名>` で実行します。パスは作業環境の絶対パスなので、置き換えてください。
4. `residual.py`、`analyze.py`、`decomp.py`、`build.py` の順で集計と比較HTMLを作ります。

## スイッチ（未指定はすべてOFF）

| 環境変数 | 内容 |
|---|---|
| SPE_PW_WAGE=β,λ,γ,α | 賃金式の候補 |
| SPE_PW_WEALTH=θ | 実質資産効果 |
| SPE_PW_RATE_C=σ / SPE_PW_RATE_I=η | 金利反応（消費・投資） |
| SPE_PW_RULE=φ | 政策金利の反応規則 |
| SPE_PW_GOV_EROSION / SPE_PW_GOV_ANCHOR | 政府の診断用 |
| SPE_PRICE_SHOCK=年:大きさ | 物価ショック試験 |
| SPE_STRUCT_PRICE=係数 | 物価の調整係数（既存のスイッチ） |

## Business Workとの統合

- 変更対象は AgentYear.py、NativeBankIncome.py、Research_Closure.py、StructPrice.py の4本と、新規の PriceWage.py です。
- パッチは固定の目印に一致しないと停止します。Work側で同じ行を変更している場合は、手で合わせる必要があります。
- 金利の経路は、銀行収益の経路（SPE_BANK_INCOME）が有効であることを前提にします。
- 統合後は、スイッチOFFで基準と一致することを最初に確認してください。
