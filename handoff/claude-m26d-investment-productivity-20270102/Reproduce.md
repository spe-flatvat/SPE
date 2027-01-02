# 再現手順

実行環境側の固定ランナーと組立スクリプトを使うため、このフォルダだけでは完結しません。

1. 基準ステージ: M24系の `build.sh` → `apply_divbracket.py` → M-26aの `apply_m26a.py` → M-26bの `code/apply_m26b.py <stage>` → M-26cの `code/apply_m26c.py <stageのコピー>`。
2. `python3 -I -B code/apply_m26d.py <stageのコピー>`。差分は `code/Stage_Diff.patch`(M-26cステージとの差)。全スイッチ未設定なら基準とバイト一致します。
3. 設定は `settings/jobs_*.txt`(生成は `code/jobs.py`、`code/jobs_pairs.py`)。実行は `code/batch.sh <stage> <runs> <jobs>` で、正式ステージは実行後に復元されます。
4. 固定対照は再計算せず参照します(一覧は `results/Reused_Reference.csv`)。
   - OFF と SAIDX: M-26cの `code/materialize.py <repo> <out>`
   - M-26c統合候補: M-26cの `Raw_Index.csv` の `C_` 実行を `<out>/m26ccand/<ケース>` に配置
5. 集計:
   - `compare.py <runs> <out> <集計先>`、`shocks.py <runs> <out> <集計先>`
   - `write_tables.py <集計先> Comparison.md Interaction_Sensitivity.md`
   - `check_equations.py <out.csv> <run:ρ,λ,ψ,θ,増強,ρ0,φmax,δS,支払能力> …`(未指定のスイッチは −1)
   - M-26aの `checks_all.py <正式code> <runs> <out.csv>`、M-25fの `analyze.py`
   - `price_coef_check.py <stage> <Price.pyのある場所>`
- `results/logs/jobs_smoke.log` の C_DF_M05_SQ は初期の賃金式の実行で、現行の出力は `jobs_smoke2` の実行です。
6. 固定Commitの照合: `python3 code/verify.py <新しいチェックアウト>`。

## 実行名

| 接頭辞 | 内容 |
|---|---|
| B | 研究基準(SAIDX + 弾性値整合 + 目標資本0.35、期待需要OFF) 12ケース |
| C | 統合候補(研究基準 + 発注残0.8 + 賃金0.15 + 省力化0.5) 12ケース |
| Sb / Sw / Ss | 発注残 / 賃金 / 省力化の単独 |
| Pbw / Pbs / Pws | 2スイッチの組(要因分解用) |
| Sn | 省力化の発注のみ(労働増強OFF) |
| Sp / Cp | 物価係数0.26(基準 / 統合) |
| Cn | 統合で支払い能力の条件を外す(診断) |
| b / w / t / r / h / d / k + 値 | 係数感度(繰越、賃金、θ、ρ0、φmax、δS、目標資本) |
| PB / PC + 記号 | ショック(基準 / 統合)。D・T・L・Lm・I・DL |
| OB / OC | 回帰(M-26d OFF / M-26c候補の設定)。固定原本と一致 |
