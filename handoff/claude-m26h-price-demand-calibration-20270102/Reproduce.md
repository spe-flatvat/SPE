# 再現手順

## 固定基準

- 依頼書 `3191c5334f7cede16da8ae61f6533d3f6e9c90ca`、M-26g Owner 裁定 `32289467f2c290ae945e8395100f3ec425d71b81`
- M-26g 成果 `7041c4a951338988ab486b35248e0a230b3db8f1`、照合記録 `2a96b1704df0c3d35dc13ad6e734c811ed6f90d9`

## ステージ

1. M-26g の `Reproduce.md` の手順で M-26g ステージを作る。
2. 複製に `python3 -I -B code/apply_m26h.py <stage>` を実行する（差分は `code/Stage_Diff.patch`）。

## 実行

- 実行定義は `code/jobs.py`、生成済みは `settings/`。`code/batch.sh <stage> <出力先> <job の絶対パス...>` で2並列実行し、終了後に正式ステージへ戻す。
- 順序：`jobs_smoke`（OFF 回帰）、`jobs_rep`、`jobs_main`、`jobs_shock`、`jobs_extra`。
- `jobs_extra_rejected` は併用できない設定で停止した5実行（記録用）。`jobs_diag` は停止の診断用で、`AgentYear.py` の検査直前に表示を1行足した複製ステージで実行する。
- 実行名：R＝研究基準、C＝R＋TAXREAL＋DEFLHIST、K＝R＋κ0.26、CK＝C＋κ0.26、CKSL＝CK＋遊休側対称化、K04／K17／K35＝R の κ 変更。
- 再利用：`N_`（＝R、M-26e）、`C_`・`Pk_`（＝K）・`PkC_`（＝CK）・C のショック（M-26g）。`results/Reused_Reference.csv` が固定 Commit とパスを示す。

## 集計と検査

```
python3 -I -B code/materialize.py <repo> <納品フォルダ> <prior> <run> ...
python3 -I -B code/compare_m26h.py <runs> <prior> <results> settings/jobs_rep.txt settings/jobs_main.txt settings/jobs_shock.txt settings/jobs_extra.txt
python3 -I -B code/tables_m26h.py <results> Comparison.md
python3 -I -B code/checks_m26e.py <runs> <prior> results/Funding_Checks.csv
python3 -I -B code/verify.py <新しいチェックアウト>
```

- `compare_m26h.py` は `code/m26g_compare.py`（M-26g の集計を無変更で複写）と `code/price_identity.py` を読み込む。
- 会計検査は M-25f の `analyze.py <正式code> <runs> <out>`（CK・K・CKSL を別ディレクトリにし、実行名を `X_DF_…`／`X_DFC_…` に揃える）。
- 停止した実行のフォルダは `<runs>` の外へ移してから集計する。
- 起動時に停止した5実行の初回の出力フォルダは、追加バッチを組み直す前に削除した。停止理由を残すため、同じ設定で再実行してログを保存した（`results/logs/rejected_rerun/`）。計算結果はもともと出力されていない。

## 生CSV

`Raw_Index.csv` が新規実行の全ファイルと再利用原本を示す。`stored_path` があるものは本納品内、`ref_commit`／`ref_path` があるものは固定原本を参照する。

## 環境

Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1。正式環境では未実行。
