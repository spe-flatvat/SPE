# Interface｜Business Work向け 外部財産所得の接続仕様（DRAFT・非採用）
契約: `Data/External_Income_Contract.json`、ベクタ: `Data/External_Income_Test_Vectors.json`（`Code/check_vectors.py`で4件PASS）、コード: `Code/ext_income.py` `Code/ext_income_api.py`。

## 置換対象と既存経路との差分
| 項目 | Work既存（79bda945） | 本候補 |
|---|---|---|
| 関数 | `AssetIncome.asset_link` / `payout` | `external_property_income`（`cap_mode='work'`で完全同値＝再現1.4e-14） |
| 負債側上限 | `min(total, max(0, 営業余剰−全法人税))` | 選択式: `work` / `none` / `os_index` / `signed_aftertax_index` |
| 損失年 | 0で下限、持分不変 | 符号付き指数なら持分減 |
| 配当/再投資 | 固定BOP比 | `dividend_share_shift`で分離比較 |
| 再投資の帰属 | CLR（閉鎖勘定） | `holder_shares`（観測可能分NFC 0.7802、残りCLR） |
| 現金配当の経路 | ROW→CLR→各主体 | 既存二レグを同額切替（新規資金なし） |
## 年次反復での接続位置
国内年次関数が請求権を作った後、`Settlement.settle`の前に本関数を呼ぶ。`os_total`・`profit_aftertax`は同一試行の値。収束反復中は`Session.trial`（状態不変）、収束後に一回だけ`Session.commit`（重複は`DuplicateCommit`、非連続年は`ValueError`）。確定時のみ持分を翌年へ持ち越す。
## 禁止・非接続
自動BOP補完・預金創出・信用・債権削除は一切生成しない（試験T9）。再投資は非現金（請求権に入れない）。シナリオ結果をネイティブON解として入力してはならない（固定入力上の部分再導出）。
## 未決事項
`cap_mode`の選択と法人課税基盤（B12-7）、対内直接投資の発行主体識別、評価基準（IIP/SNA/時価）、外国側利益の駆動、保有者帰属を国内所得・消費・投資・税へ接続する範囲。
