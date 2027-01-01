# M-25e 再現手順（M-25f向け）

## 固定入力

- 正式Engine v7.0：d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74（Runtime/bank_cb、config、inputs、code/Checks.py）
- 実行系：M24ah の Run_Cases.sh（code/Run_Cases.sh に写し）と M22 統合ランタイム
- 研究モジュール：M25B.py、M25C.py、M25D.py、M25E.py と適用スクリプト（code/ に同梱）
- OFF照合の固定原本：716a6dcbbe617fc0dfe81e613eddf44137faac5b の handoff/claude-m25b-corporate-credit-20270101/raw/（V0_ZERO_SQ、V0_ZERO_F、CTRL_ZERO_N3、CTRL_M05_SQ、CTRL_M05_F、CTRL_M05_N3）
- 依頼書：054b7743ddfab827e9b5d9a0104ce6a21ee14ea5

## 手順

1. 正式版のstageを複製し、順に適用する（各スクリプトは引数にstageフォルダー）。
   apply_m25b.py → apply_m25a_e.py → apply_m25c.py → apply_m25d.py → apply_m25e.py
   適用後の正式版との差分は code/stage.diff。
2. 実行ルートの stages/bank_cb に適用後のstageを置き、`bash Run_Cases.sh <M22 package> <ROOT> <jobs> <inputs> 2`。
3. settings/jobs_A.txt（OFF、CAND、各 複合・平穏）、jobs_B.txt（単独・段階差）、jobs_S.txt（感度）、jobs_L.txt（審査の診断）、jobs_H.txt（停止の再現と修正）。
4. `python3 -I -B code/analyze.py <正式Checks.pyのdir> <runs> <out>`。停止の再現実行（HBX）は別フォルダーに置く。
5. `python3 -I -B code/diag_credit.py <stage> <out.csv>`（延滞の単体試験）。
6. stageを正式版に戻し、差分が無いことを確認する。

code/run.sh、batch.sh、stage.sh、build.sh は実行時のローカルパスを含む記録用。jobs.py は jobs_A／B／S の生成元で、入力はM-25dの code/jobs.txt。

## 期待値

| 項目 | 期待値 |
|---|---|
| OFF 6ケース | 固定原本とCSVがバイト一致（同じ環境の場合） |
| CAND 0% SQ 複合、累計実質GDP | 14,626.35兆円 |
| CAND 0% N3 複合、累計実質GDP | 13,970.13兆円 |
| CAND −0.5% N3 複合、累計実質GDP | 13,399.81兆円 |
| 2027年度の生産能力（0%） | 555.666兆円 |
| HBX_M05_N3 | 2036年度まで受理、2037年度で停止 |
| HBS_M05_N3 | 2055年度まで受理、反復最大64 |
| 全検査 | 不合格なし（results/Checks.csv） |

全年・全指標は results/Annual.csv。

## 停止条件

- OFF照合が不一致（同一環境で）。
- 解法残差が1×10⁻⁸以上、または反復上限で停止。停止した構成だけをSTOPし、受理年だけを残す。補間しない。
- 資産別ロールフォワード、連結一致、相手勘定のいずれかが不合格。
- 許容差や反復上限を変えないと通らない場合。

## 生CSV

raw/<区分>_<ケース>/ に出力CSVを個別に格納。OFF 6実行は固定原本と一致するため重複格納しない（results/Off_Identity.csv）。パッチ無し4実行もOFFと一致するため格納しない。サイズとSHA-256は Manifest.csv。

区分：OC（正式・平穏）、V6（CAND複合）、V6C（CAND平穏）、V1（解法のみ）、V2（+CAPITAL）、V3（+FIRM）、V4（解法+NORMAL・DAMAGE）、V5（解法+住宅ローン）、SRAW、SH047、SH066、STFP0、SSIG、STH05、STH08、ST25、SMAT、SLEV、SLEV145、SLEV130、HBS、HBX。

## 環境

Python 3.13、numpy 2.5.3、pandas 3.0.5、2並列。乱数なし。1実行は約75〜210秒。公式環境（Python 3.12.16、numpy 2.3.5）では未実行。
