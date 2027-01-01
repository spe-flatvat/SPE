# M-25d 再現手順

## 固定入力

- 正式Engine v7.0：d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74（Runtime/bank_cb、config/Representative.txt、inputs）
- 実行系：M24ah の Run_Cases.sh と M22 統合ランタイム
- M-25a：a637f07dbe74d78dd20dafb9e5aa6053d31f8e80（apply_m25a.py、同じ内容を code/ に同梱）
- M-25c：f21df854e2adece4380bc81e4c8ba46d3fea9bb6（RHBだけで使用）
- OFF照合の固定原本：716a6dcbbe617fc0dfe81e613eddf44137faac5b
- 依頼書：dc7a07e70123f4c77a7f9b2f3250f41163f82d6a

## 手順

1. 正式の実行ルートを作り、stages/bank_cb を正式版にする。
2. `python3 -I -B code/apply_m25a.py <stage>`、続けて `python3 -I -B code/apply_m25d.py <stage>`。
3. code/jobs_first.txt と code/jobs.txt を `bash Run_Cases.sh <M22 package> <ROOT> <jobs> <inputs> 2` で実行。
4. RHB（jobs_r.txt）とCB0（jobs_cb.txt）は、さらに `python3 -I -B code/apply_m25c.py <stage>` を適用して実行。
5. `python3 -I -B code/identity.py <repo> <runs> OFF_Identity.csv`
6. `python3 -I -B code/compare.py <正式Checks.pyのあるdir> <runs> results/`
7. stageを正式版へ戻し、差分がないことを確認する。

code/run.sh は実行時のローカルパスを含む記録用。code/AgentYear.diff はD・L適用後の正式版との差分（fin_credit.pyを含む）。

## 実行上の記録

- 最初の一括実行の RHB 2件は apply_m25c.py が未適用でM-25cが効かないため破棄し、適用後に再実行した（logs/run_all.log と run_r.log）。
- CB0のため M25D.py に任意の共通基準スイッチ（SPE_M25D_Y0／P0、未指定なら不使用）を後から追加した。追加後のコードで HB_ZERO_N3 を再実行し、108ファイル一致を確認した。
- 停止：HB_M05_N3（logs/HB_M05_N3_Execution.log）。

## スイッチ（すべて既定OFF）

SPE_M25D_DEMAND=1、SPE_M25A_HH_MORTGAGE=θ、SPE_M25A_HH_TERM、SPE_M25D_{DELTA, LAMBDA, KAPPA, ETA_Y, ETA_P, USABLE, SHOCK_UC, HH_SHIFT, Y0, P0}

## 実行名

X_<区分>_<ケース>。OFF（対照）、HD（=D）、HL（=L）、HB（=D+L）、RHB（+M-25c）、CB0（共通基準）、CALM／CHD／CHB（平穏）、EY0/1、EP0/1、K100、LM05/20、DL047/066、U0、NUP/NDN、UCUP/UCDN、T40/64/86（θ）、Y15/35（期間）。

## 生CSV

raw/<区分>_<ケース>/ に47実行の出力CSVを個別に格納。OFF 6実行は固定原本と一致するため重複格納していない（results/OFF_Identity.csv）。サイズとSHA-256は Manifest.csv。

## 環境

Python 3.13、numpy 2.5.3、pandas 3.0.5、2並列。乱数なし。1実行は約70～160秒。
