# Business独立検算用：期待値と重点項目（M24at）

状態：Claude側の自己検査のみ。下記は期待値であり、独立確認ではありません。

## 期待値

| 内容 | ファイル |
|---|---|
| 全81本の生CSVのサイズ・SHA-256 | `Results/Raw_Run_Hashes.csv` |
| 年次値（78本） | `Data/Annual_Comparison.csv`、`Data/Public_Candidate_Annual.csv` |
| 本線24本の要約 | `Data/Mainline_24.csv` |
| 検査結果 | `Results/Checks.csv`、`Results/Case_Checks/` |

別の数値ライブラリではバイト一致しない可能性があります（Report §6）。年次値の差の大きさで比較してください。

## 重点項目

1. `Runtime/bank_cb` の差分2ファイル：参照値が前年の受理済み解であること、2027年が2026年台帳の175.775兆円であること。
2. 各年の `screening_base_nfc`（t年）＝ `screening_base_nfc_current_year`（t−1年）。
3. `SPE_CREDIT_BASE` 未指定でM24arと一致すること。
4. −0.5%N3の投資ゼロ年（平時2054、台湾2055、南海2052、複合2053）と、その年の上限・残高・銀行自己資本。
5. 初期値感度：新方式で0.05兆円を超える別解が出ないか（配当支払額が最初に分かれる例あり）。
6. C13Y超過の2本（GM_CP_PS0_F、GM_CP_PS4_F）。
7. 元環境（3.12.16／2.3.5／2.2.3／1.17.0）で、同一コードの旧平時SQと新平時SQ・N3を実行し、環境差を分離すること。
