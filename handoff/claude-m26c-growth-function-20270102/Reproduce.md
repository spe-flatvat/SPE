# 再現手順

実行環境側の固定ランナーと組立スクリプトを使うため、このフォルダだけでは完結しません。

1. 基準ステージ: M24系の `build.sh` → `apply_divbracket.py` → M-26aの `apply_m26a.py` → M-26bの `code/apply_m26b.py <stage>`。
2. `python3 -I -B code/apply_m26c.py <stageのコピー>`。差分は `code/Stage_Diff.patch`。全スイッチ未設定なら基準とバイト一致します。
3. 設定は `settings/jobs_*.txt`(生成は `code/jobs.py`)。実行は `code/batch.sh <stage> <runs> <jobs>` で、正式ステージは実行後に復元されます。
4. 固定対照は再計算せず参照します。`code/materialize.py <repo> <out>` がOFF対照(`results/Base_Reference.csv`)とSAIDX対照(M-26bと補完の `Raw_Index.csv`)を組み立て、SHA-256を照合します。
5. 集計:
   - `compare.py <runs> <out> <集計先>`
   - `interaction.py <runs> <out> <集計先>`
   - `write_tables.py <集計先> Comparison.md Interaction_Sensitivity.md`
   - `check_equations.py <out.csv> <run:係数,期待,弾性値> …`
   - M-26aの `checks_all.py <正式code> <runs> <out.csv>`、M-25fの `analyze.py`(候補12ケース)
   - `cmp.py 実行=対照 …`(バイト照合)
6. 固定Commitの照合: `python3 code/verify.py <新しいチェックアウト>`。

## 実行名

| 接頭辞 | 内容 |
|---|---|
| C | 統合候補 12ケース |
| E / T / A | 期待需要 / 目標資本 / 弾性値整合の単独 |
| K0 / K1 | 統合で係数 0 / 1.0 |
| PB / PC + 記号 | ショック(基準 / 候補)。D・T・L・I、2は規模2倍 |
| OB / OS | 回帰(OFF / SAIDXのみ)。固定原本と一致 |
