# 再現手順

## 固定基準

- M-26f Owner裁定 `cca701c07b61de62a9210ff7a988853693e7710f`、依頼書 `95c627c617415e9fd61dd4237d2ff175338a8997`
- M-26f成果 `10e896674d572109a7f874b232ece1fc2a4263c6`、照合記録 `39e16208cdc8a951fdca8d0345fbea83d0a4dc6c`
- M-26e成果 `64fb72b5eb5e25af2b4ac693691010aa59f5b91f`

## ステージ

1. M-26fの`Reproduce.md`の手順でM-26fステージを作る。
2. 複製に `python3 -I -B code/apply_m26g.py <stage>` を実行する(差分は`code/Stage_Diff.patch`)。

## 実行

- 実行定義は `code/jobs.py`、生成済みは `settings/`。`code/batch.sh <stage> <出力先> <job...>` で2並列実行し、終了後に正式ステージへ戻す。
- 実行名：R＝研究基準、C＝候補、Tr/Dh＝単独、Nb/Pa＝既存の価格規則、Pk/PkC＝物価感応度0.26、Cw＝候補＋賃金接続。
- ショックは接頭辞R(基準)またはC(候補)に VT(税)、CS(費用)、WG(賃金)、DM(需要)、TF(生産性)。
- 税率ショックはSQとN3だけで使う(Fの拡大部門は税率を直接参照する経路があり、診断値が届かないため)。
- Rの12ケースはM-26eの`N_`原本を参照再利用。`R_DF_M05_SQ`と`R_DF_ZERO_N3`は一致確認の再実行。

## 集計と検査

```
python3 -I -B code/materialize.py <repo> handoff/claude-m26f-productivity-calibration-20270102 <orig> N_<case> ...
python3 -I -B code/compare_m26g.py <runs> <orig> <results> settings/jobs_*.txt
python3 -I -B code/tables_m26g.py <results> Comparison.md
python3 -I -B code/sha_compare.py <runs> <M-26fのRaw_Index.csv> R_DF_M05_SQ=R_DF_M05_SQ R_DF_ZERO_N3=N_DF_ZERO_N3
python3 -I -B code/verify.py <新しいチェックアウト>
```

会計検査はM-25fの`analyze.py <正式code> <runs> <out>`(R・Cを別ディレクトリにし、実行名を`X_DF_…`／`X_DFC_…`に揃える)と、M-26eの`checks_m26e.py <runs> <orig> <out.csv>`を無変更で使用。

## 生CSV

`Raw_Index.csv` が新規実行の全ファイルと、再利用した`N_`原本を示す。`stored_path` があるものは本納品内、`ref_commit`/`ref_path` があるものは固定原本を参照する。

## 環境

Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1。正式環境では未実行。
