# 実行手順 (F政策効果伝達経路 独立調査 / Claude 2026-12-09)
入力はすべて固定Commitの読み取り専用: C4.2 fixed `cd7590c2…`(Annual/C5), 隔離再実行したC4.2ランナーのruntime trace(f.json; NONE mode), 資本回復 `5fa8272d…`(Capital.py/Parameters.json/Capital_Annual_*.csv)。
`sh Code/Run_All.sh <runtime dir> <C4.2 fixed dir> <capital fixed dir> <新規空のResults dir>` で全Resultsを再生成(新規空ディレクトリに出力し過去同名結果と混在させない)。
Verify.py は ALL_PASS で exit 0。マクロ新規実行は無く、既存固定結果の会計再編と資本回復scheduleの限定反実仮想のみ。
注: F_Connection_Audit.csv は手作成の監査表(生成物ではない)。Run_All.shが未存在時に同梱版をコピーする。
