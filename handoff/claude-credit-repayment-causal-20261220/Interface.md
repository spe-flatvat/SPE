# Interface｜信用返済の原因解析に基づく接続仕様(候補・非採用)

本仕様はWorkが採否を判断する候補。満期延長・借換え・返済免除・追加資金・審査閾値変更は含まない。固定入力上の部分再導出であり、内生マクロ再計算(GDP・消費・投資・税収)は行っていない。

## 提供物
- `Code/credit_engine.py`:純関数(入出力なし、入力を変更しない)
  - `pool_step(inc, arrears, funds, maturity=5, lgd=0.5)`:固定 `fin_credit.step` の返済部と同一規則の再現(50本のランダム12年経路で一致)。
  - `cohort_new()` / `cohort_step(state, year, draw, funds, term=5, lgd=0.5)`:候補。貸出コホート別の約定(実行年の翌年から term 回の元本均等返済)、先入先出の弁済、期日経過分(延滞)と未到来分の分離、同一年の重複コホートは `RuntimeError`。資金を作らず、延滞は取り消さず、満期を延ばさない。
- 契約(入力):`draw`(当年実行額=Work既存の `credit_draw_nfc/hh`)、`funds`(返済に使える当年の借手資金)。出力:`paid`、`due_total`(期日到来・未払含む)、`instalment_due`、`arrears_close`(期日経過・未払の元本)、`not_yet_due`(未到来)、`inc_close`、`new_arrears`、`provision`。
- 手計算ベクタ:`Data/Hand_Vectors.json`(V1–V6、期待値は手計算で記入)。試験:`Code/tests.py`(18件)。

## Workでの最小置換点(候補)
1. `fin_credit.step` の `serve()`:逓減式(残高×1/maturity)を `cohort_step` の約定に置換。固定規則は maturity=5 でも単一貸出が5年後に32.8%残る(`Contract_vs_Pooled_Schedule.csv`、V3)。コホート別の元本・実行年を `Session` 状態に保持する。
2. 返済資金の定義(`NativeCredit.evaluate` の `hh_funds/nfc_funds`、`AgentYear.patch` の `credit_funds_*`):現状は期首の借手預金のみ。当年の営業キャッシュフローを返済に使えるか、設備投資・賃金・税・配当との返済順位をどうするかは**Owner/Work判断事項**(約定債務を任意支出より先に履行する根拠はあるが、投資を押し下げる効果は本解析で未計算)。
3. 延滞の表示:`arrears_close`(期日経過)と `not_yet_due`(未到来)を分けて出力列に追加する(現行は延滞=全元本に見えるが、これは約定が全て経過した結果)。
4. 審査:現行の借手上限(6×(利益−税+CFC)−既存借入)はフロー基準で、将来の返済日の現金とは無関係。`Forward_Coverage_Gap.csv` が示す差を参照(閾値変更は結果改善目的では導入しない)。
5. 海外の金融勘定欠落(別件、FCE報告):NFCの未払受取の約82%(2027–42累計 554.5/678.6)がROW由来。自動BOP補完ゼロの境界のもと本件では修正しない。

## 再計算ケース(Work、提案のみ・未承認)
- R1:置換点1のみ(コホート約定、資金定義は現行)。
- R2:R1+置換点2(当年キャッシュフロー返済を許す。順位はOwner決定)。
- R3:R1+置換点3(出力列のみ、数値差0であること)。
- 各ケースで確認:元本の保存(実行−返済=残高)、延滞≤残高、預金の同額創造・消滅、同一年の二重確定なし、収束閾値1e-8。
