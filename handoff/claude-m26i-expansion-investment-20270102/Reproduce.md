# 再現手順

## 固定基準

- 依頼書 `cb0f869d4ad0a323e14ae44d94295fc613c68df4`、M-26h Owner 裁定 `44ff3328c78a8291ad061ec50bcac464a884c393`
- M-26h 成果 `2b9646e3802bc218656d787e7549b1f4afa026b9`、照合記録 `73d16c31aa22bfc38f2febd0db9ab2d34fa1b3db`

## ステージ

1. M-26h の `Reproduce.md` の手順で M-26h ステージを作る。
2. 複製に `python3 -I code/apply_m26i.py <stage>` を実行する（差分は `code/Stage_Diff.patch`）。

## 実行

- `python3 -I code/jobs.py <M-26h の settings> <出力先>` で実行定義を作る（生成済みは `settings/`）。
- `code/batch.sh <stage> <出力先> <job の絶対パス...>` で2並列実行し、終了後に正式ステージへ戻す。
- 順序：`jobs_smoke`（OFF 回帰と初回確認）、`jobs_main`、`jobs_sens`、`jobs_shock`。`jobs_af` は修正後の再実行分、`jobs_diag` は停止の診断用。
- 診断用ステージは、`AgentYear.py` の供給上限の検査直前に表示を足した複製（`code/diag_patch.py`）。
- 実行名：R・C・CK は再利用（M-26h の定義）。M＝CK＋供給枠修正＋使用者費用 0.25。他の接頭辞は `code/jobs.py` の `SENS`・`SHOCK`。

## 集計と検査

```
python3 -I code/restore.py <repo> <prior> X_CK_DF_M05_SQ=CK_DF_M05_SQ ...   # 左の X_ は不要（自動で付く）
python3 -I code/compare_m26i.py <runs> <prior> <results> <M-26h の jobs_main/rep/shock> settings/jobs_*.txt
python3 -I code/decomp.py <results>/Decomposition.csv <label=run> ...
python3 -I code/tables_m26i.py <results> Comparison.md
python3 -I code/checks_m26e.py <runs> <prior> <results>/Funding_Checks.csv
python3 -I code/regress.py <run> <参照 run>
python3 -I code/verify.py <新しいチェックアウト>
```

- `restore.py` の引数は `ラベル_ケース=実行名` です。出力フォルダ名には `X_` が自動で付きます。
- `compare_m26i.py` は M-26g の集計関数（`code/m26g_compare.py`）と M-26h の `code/price_identity.py` を読み込みます。`code/` に置いた複写を使う場合は、ファイル内のパスを合わせてください。
- 会計の標準検査は M の12実行を `X_DF_…`／`X_DFC_…` の名前で並べて実行します。

## 生CSV

`Raw_Index.csv` が新規実行の全ファイルと再利用原本を示します。`stored_path` があるものは本納品内、`ref_commit`／`ref_path` があるものは固定原本を参照します。

## 実行数

- 新規の正常終了：62（回帰2、M 12、感度36、ショック等12）。
- 停止：初回の発注優先6、診断で再現した停止1（DGVT）、私の表示行の誤りによる起動停止2（出力は削除済み）。
- 再利用：R 12、C 12、CK 12、CK のショック 9。

## 環境

Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1。正式環境では未実行。
