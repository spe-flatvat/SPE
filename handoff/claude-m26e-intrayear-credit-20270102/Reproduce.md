# 再現手順

## 固定基準

- M-26d成果 `12d8624e80f3c6677d98dd61cf4d7c07f89f4a37`、照合記録 `1968e6b72785d52cb2d6e60c36f505970172b678`
- Owner裁定 `3e3d71a1d0677dc906dc0faeda606d282a6a563f`、依頼書 `2d28ef65cb64c43826f52119a4d0eae6fecbee01`

## ステージ

1. M-26dの`Reproduce.md`の手順でM-26dステージを作る。
2. 複製に `python3 -I -B code/apply_m26e.py <stage>` を実行する(差分は`code/Stage_Diff.patch`)。

## 実行

- 実行定義は `code/jobs.py`、生成済みは `settings/`。`code/batch.sh <stage> <出力先> <job...>` で2並列実行し、終了後に正式ステージへ戻す。
- 実行名: R=研究基準、N=R+3スイッチ、Fl/Iy/At=単独、CN=統合+3スイッチ、SI/SE=期中/期首の不足ショック(r=接続なし、n=接続あり、h=承認50%、z=承認0)、Kp/Kz=金融の借入上限、OFF=回帰。
- DF_M05_SQ、DF_M05_F、DF_M05_N3、DF_ZERO_N3のRは、M-26dの`Sb_`原本を参照再利用(再実行なし)。
- `settings/jobs_smoke.txt`のN_DF_M05_SQは最終版コードでの実行。配当の修正前の出力は納品していない。OFF_DF_M05_SQは修正前の版で実行した(修正はスイッチONの経路だけ)。OFF_DF_M05_N3は最終版。

## 集計と検査

```
python3 -I -B code/compare_m26e.py <runs> <M-26d実行> <agg>
python3 -I -B code/tables_m26e.py <agg> Comparison.md
python3 -I -B code/checks_m26e.py <runs> <M-26d実行> checks_m26e.csv
python3 -I -B code/classify.py   # M-26dの保存ログの分類(パスはスクリプト内)
```

既存検査は M-26a の `checks_all.py` と M-25f の `analyze.py` を無変更で使用。

## 生CSV

`Raw_Index.csv` が全実行の全ファイルを示す。`stored_path` があるものは本納品内、`ref_commit`/`ref_path` があるものは固定原本を参照する。サイズとSHA-256は同表と `Manifest_SHA256.csv`。

## 環境

Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1。正式環境では未実行。
