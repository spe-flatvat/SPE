# M-25c 再現手順

## 固定入力

- 正式Engine v7.0：d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74（Runtime/bank_cb と config/Representative.txt、inputs）
- 実行系：M24ah の Run_Cases.sh と M22 統合ランタイム（固定配布どおり）
- M-25b固定原本（MBと非影響の照合）：716a6dcbbe617fc0dfe81e613eddf44137faac5b
- 群別台帳のコード（RMだけ）：6933c900439b52de49b407b91c51a6f541c71343 の handoff/claude-m25b-credit-circulation-followup-20270101/code/（apply_m25b.py、M25B.py）
- 依頼書：f002e687d04f16e40334c17485699139e1b7bbe2

## 手順

1. 正式の実行ルートを作り、stages/bank_cb を正式版にする。
2. `python3 -I -B code/apply_m25c.py <ROOT>/stages/bank_cb`（各置換は1か所一致が必須）。
3. `python3 -I -B code/jobs.py <Representative.txt> jobs_main.txt`。
4. `bash Run_Cases.sh <M22 package> <ROOT> jobs_main.txt <inputs> 2`。jobs_off.txt も同じ。
5. RMは、正式版の写しに apply_m25b.py、続けて apply_m25c.py を適用して jobs_credit.txt を実行する。終了後は正式版へ戻す。
6. `python3 -I -B code/identity.py <repo> <runs> identity_off.csv`
7. `python3 -I -B code/decompose.py <runs> Decomposition.csv`
8. `python3 -I -B code/compare.py <正式Checks.pyのあるdir> <runs> results/`（MBは固定原本の FULL_<case> を <runs>/X_MB_<case> に置く）

code/run.sh は実行時のローカルパスを含む記録用。code/AgentYear.diff は正式版との差分。

## 実行名

X_<区分>_<ケース>。区分：OFF（対照）、R、CN/CD/CS（単独）、RE（期待需要=希望需要）、SG142/SG251、PHI05/PHI20、U90/U100、XUP/XDN、UCUP/UCDN、RET0、G05/G10、RG05/RG10、CALM/RCALM、RM（信用接続）。

## 環境

Python 3.13、numpy 2.5.3、pandas 3.0.5、2コア。乱数なし。1実行は約70～250秒。

## 生CSV

raw/<区分>_<ケース>/ に今回の47実行の出力CSVを個別に格納。MB（6実行）は固定原本を参照し、重複格納していない。サイズとSHA-256は Manifest.csv。
