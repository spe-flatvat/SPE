# M-25f 再現手順

## 固定入力

- 正式Engine v7.0：d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
- M-25e（固定対照と研究モジュール）：ddc41a6dc861d81174cc5e618e814e7e4414f5c6 の handoff/claude-m25e-integrated-circulation-20270101/
- 式版の固定原本：716a6dcbbe617fc0dfe81e613eddf44137faac5b の handoff/claude-m25b-corporate-credit-20270101/（Manifest.csv）
- 依頼書：e8a1fdb40407ff538ff9e7fbdd942aac71df3cfe

## 手順

1. M-25eの手順で stage を作る。M25E.py だけ、このフォルダーの code/M25E.py に置き換える（差分は code/M25E_vs_M25e.diff）。
2. settings/jobs_C、R、D、S、F、M を M-25e と同じ実行系で走らせる（2並列）。
3. `python3 -I -B code/sna_extract.py <SNAのフォルダー> SNA_values.csv`
4. code/ の中で `python3 -B analyze.py <正式Checks.pyのdir> <runs> <results> <M-25eのフォルダー> <M-25bのManifest.csv>`
5. `python3 -B tables.py <runs> <M-25eのraw> <results>`
6. stage を正式版に戻し、差分が無いことを確認する。

code/build.sh、batch.sh は実行時のローカルパスを含む記録用。

## 区分（ジョブ名と raw のフォルダー名）

| 名前 | 内容 |
|---|---|
| CAL／CALC | 候補（複合／平穏） |
| V6／V6C | M-25eのCAND（固定対照） |
| O／OC | 式版（研究スイッチ無し） |
| F###／F###C | 3桁は NORMAL、DAMAGE、FIRM のON(1)/OFF(0)。111はV6 |
| V1、V2、V3 | M-25e：解法のみ、+CAPITAL、+FIRM |
| V2U、V2R | V2に一律償却率／帰属家賃非連動（診断） |
| CSPLIT、CDELTA | CANDに分割だけ／償却率だけを適用 |
| CH047、CH066 | CALの住宅償却率4.7%／6.6% |
| CM035、CT30 | CALの住宅ローン比率0.35／期間30年 |

## raw に置かないもの

- 回帰の9実行（O 6、V6 0% SQ、V6C 0% N3、HBS）は固定原本とバイト一致のため置かない（results/Regression.csv）。
- V1、V2、V3、V6、V6C、OC は M-25e の raw を固定参照する。

## 期待値

| 項目 | 期待値 |
|---|---|
| CAL 0% SQ複合、累計実質GDP | 14,600.79兆円 |
| CAL 0% N3複合 | 13,901.23兆円 |
| CAL −0.5% N3複合 | 13,347.98兆円 |
| 検査 | 停止2件以外は全て合格 |

## 独立検算の対象（依頼先への引き継ぎ）

1. Calibration.md の分割・償却率の算術と部門定義。
2. i033：V2−V1とV2Uの支出分解（results/i033_*.csv）。
3. i034：恒等式と8通りの寄与（results/i034_*.csv）。
4. m25-i036の住宅投資の範囲。
