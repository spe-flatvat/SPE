# 候補の設定と差分

基準の環境変数列は固定原本 M24at（9266075115c45552bc2f370f5f7e429e30007606）の Config/Jobs.txt 先頭24行。各候補はその末尾に下表を追加するだけです。全ジョブの全文は Config/Jobs.txt と Config/Jobs_CB_Rate.txt。

| 名前 | 追加した環境変数 |
|---|---|
| B0 | なし（M24at原本を再利用） |
| B1 | SPE_NFC_DIV=OCF |
| B2 | SPE_CB_FACILITY=COND |
| B3 | B1＋B2 |
| B4 | B3＋SPE_GOV_DELIVERY=SUPPLIER_CREDIT（κ既定0.25） |
| B3CBP／B4CBP | B3／B4＋SPE_CB_DEMAND=PRIVATE |
| B3CB2 | B3＋SPE_CB_CEILING=0.02 |
| B0L26／B3L26 | B0／B3＋SPE_BANK_LIQ_MIN=0.26318857302428656（観測流動性比率の全量） |
| B3L01（B0L01） | B3（B0）＋SPE_BANK_LIQ_MIN=0.01（B0L01は先行調査のD3LIQを再利用） |
| B3CBR175 | B3＋SPE_CB_RATE=0.0175 |
| B1STRICT | 先行納品の DIVF（SPE_NFC_DIV=FREE）を再利用。参考のみ |

本線候補には、FREE・維持投資向けの部分融資・REFI VIABLE・借り手上限の撤廃を含めていません。先行の INTDIVO は部分融資と借換えを含むため、B3・B4と同一視していません。

## コード差分

- B0〜B4と、金利以外の感応度：先行納品 0ca39fd43afc754a5c7005838d0e7d1d342685ce の handoff/claude-post-m24-integrated-financial-constraints-20261228/Runtime/bank_cb を**無変更**で使用。M24atとの差分は同納品の Code/Runtime_Diff_vs_M24at.patch。新規スイッチはすべて既定OFFで、全OFF回帰（6ケース・635ファイル一致）は同じコードのため再利用します。
- B3CBR175だけ：Code/Runtime_CB_Rate.patch（NativeCBOps.py の貸付金利を環境変数で上書き可能にする1行。未指定なら1.5%）。
