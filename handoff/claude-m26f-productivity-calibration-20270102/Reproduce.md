# 再現手順

## 固定基準

- M-26e成果 `64fb72b5eb5e25af2b4ac693691010aa59f5b91f`、照合記録 `cb4ea94401f6da96013853861c60dc468a3e544e`
- Owner裁定 `1208520948999df424896c832569628b554259b0`、依頼書 `a54e4655c1c02f2cb5ec0ce47c7fadd32ad40196`

## ステージ

1. M-26eの`Reproduce.md`の手順でM-26eステージを作る。
2. 複製に `python3 -I -B code/apply_m26f.py <stage>` を実行する（差分は`code/Stage_Diff.patch`）。

## 実行

- 実行定義は `code/jobs.py`、生成済みは `settings/`。`code/batch.sh <stage> <出力先> <job...>` で2並列実行し、終了後に正式ステージへ戻す。
- 実行名：R=研究基準、C=較正候補、Ls=省力化のみ、Lb/Lw=修正A/Bのみ、Zn=労働効果OFF、Plo/Phi=φmax、Rlo/Rhi=ρ0、Drob/Dav/Dsw=δS、Lag=稼働遅延、Rw/Cw=賃金、RD/CD=需要ショック、RL/CL=就業者減、OFFs=回帰。
- Rの12ケースはM-26eの`N_`原本を参照再利用（再実行なし）。`R_DF_M05_SQ`は一致確認のための再実行。

## 集計と検査

```
python3 -I -B code/materialize.py <repo> handoff/claude-m26e-intrayear-credit-20270102 <orig> N_<case> ...
python3 -I -B code/compare_m26f.py <runs> <orig> <results> settings/jobs_main.txt settings/jobs_rep.txt
python3 -I -B code/tables_m26f.py <results> Comparison.md
python3 -I -B code/checks_m26e.py <runs> <orig> <results>/Funding_Path_Checks.csv
python3 -I -B code/sha_compare.py <runs> <Raw_Index.csv> <新実行>=<原本実行>
```

`checks_m26e.py` はM-26eの納品コード、既存の会計検査はM-25fの `analyze.py` を無変更で使用（実行名を `X_DF_…`／`X_DFC_…` の形に揃えて実行）。

## 生CSV

`Raw_Index.csv` が新規実行の全ファイルと、再利用した`N_`原本を示す。`stored_path` があるものは本納品内、`ref_commit`/`ref_path` があるものは固定原本を参照する。サイズとSHA-256は同表と `Manifest_SHA256.csv`。

## 環境

Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1。正式環境では未実行。
