# 再現

対象はSQ C−0.5%平時2026–2055。固定依頼書は `6977a0f6b209205fdbb90e8f9fa1308ff1e90c65`。
海外統合固定納品 `26659ef171cc4ba986e493c5bbc569fa2d5f2ace` の手順で実行基盤と `stages/row_native` を用意する。既存の `row-runs/C{1,2}E1` と固定社会保障 `c1d318cafa5c217e1036609c303048f83a4ad8ab` 由来の `ss-runs/C{1,2}S2` を比較用に保持する。以下の `d` は納品ディレクトリの絶対パス。

```bash
bash "$d/Code/Stage.sh" stages/row_native stages/discontinuity
for case in C1E0 C2E0 C1E1 C2E1 C1A C2A C1B C2B; do
  bash "$d/Code/Cases.sh" "$PWD" "${case}" "$PWD/diagnostic-runs/${case}"
done
bash "$d/Code/Cases.sh" "$PWD" C1E1 "$PWD/diagnostic-runs/C1R"
PYTHONPATH=stages/discontinuity python3 "$d/Code/Test_Routes.py"
python3 "$d/Code/Analyze.py" "$PWD" "$d"
(cd "$d" && sha256sum -c SHA256SUMS.txt)
```

RはC1 E1の再実行。E0は海外統合OFFの固定対照。各ケースの全実行ログは Logs。ケースBは現保有者帰属と旧債優先を保った未確認相殺の反実仮想。ケースAは旧債の優先だけを外し、同じ請求内の保有者帰属を保つ。E0の旧FCEは当年清算後に旧債を処理するため、AとE0の決済順序は別条件。

年次Traceは確定結果のみ。Accepted_Iterations.csvは採択された最終試行の残差。2026年は固定アンカーのため予算・選択の未算出欄は空欄。家計消費・企業投資は名目と同じ年のモデルデフレータで割った実質系列を併記する。窓内累計はフローに限定し、資本・預金・未払・供給能力・資金枠は2055年時点値。投資の実現内訳は既存の更新先行と更新振替に従い、配分後の拡張を残額として表示する。信用理由と政府未払の原年・相手先は個別表を参照。

保全は新規bareリポジトリへ配布Commitを取得してから Verify_Custody.py で実行する。受領レシートはコミット自己参照を避け、固定納品の外に記録する。
