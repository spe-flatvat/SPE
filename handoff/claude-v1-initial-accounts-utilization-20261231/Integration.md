# Work統合への組み込み手順

基底は Claude 299e0905 の段階コードです。変更は次のとおりで、すべて既定OFFです。

| ファイル | 内容 |
|---|---|
| code/BaseAccount.py（新規） | SPE_BASE_ACCOUNT=SNA_FY2024。2026年度の固定行だけを再構成します |
| code/AgentYear.diff | (1) BaseAccount の適用 (2) 2026年度の行の形成・減耗の表示 (3) SPE_TARGET_CAPACITY=EX_DISRUPTION |

前提

- SPE_STRUCT_CAPITAL=USER_COST（目標資本の修正に必要です）。
- SPE_GOV_INCOME=FULL のとき、帰属家賃を非現金にします。
- SPE_ANCHOR_FORMATION=ON の条件で検査しました。OFFの組合せは計算していません。
- 観測値パッケージの gdp_Cpriv / gdp_G / gdp_GFCF / gdp_X / gdp_M / gdp_cfc を使います。

Work先行・較正の実装（価格・貿易の係数）とは別の箇所です。BaseAccount は `run_income.IncRun.year` を文字列の置換で差し替えるので、元コードが変わると置換が失敗して停止します。

採否はOwner裁定です。BaseAccount は定義の整合として組み込めます。目標資本の修正は行動の仮定を含むため、研究条件に留めることを勧めます。
