# 再現手順

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。正式V1は `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1`。入力は `f0aac312cfef9bd18917c1fc031fc4a0a6fb1a8a` の `handoff/chatgpt-v1-demand-investment-calibration-20261231/inputs`。変数には絶対パスを指定する。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash "$pkg/run.sh" setup "$runtime"
patch --batch --forward --fuzz=0 -d "$runtime/stages/bank_cb" -p1 < "$delivery/code/Integrated.patch"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/config/Representative.txt" "$inputs" 2
```

実行ルートには固定依存キャッシュに加え、並列ケースごとの一時作業領域が必要。個別ドライバの終了値と受理最終年を確認する。2026年度は固定アンカー。30実行期は2027–2056年度。長期は2026–2075年度の50行で、実行は49期。

## 集計と差し替え

- `Collect.py RUNTIME CLAUDE_DELIVERY WORK_CALIBRATION_DELIVERY OFFICIAL_ANNUAL DELIVERY` に実行ルートと固定納品のディレクトリを渡す。Claudeは `299e0905417a972cbbdf9a5da5510d0ba7506654` の資本財価格・初期需給納品、Workは `b52afc20e089cc6d0e5ad81cc261aefca70141de` の較正補完納品。OFFICIAL_ANNUAL は正式V1の Data/Annual_Comparison.csv。
- 年次表のキーは `version,policy,year`。名目・実質の金額はモデルの兆円、一人当たり実質GDPは円、稼働率は百分率。比較先に存在しない系列は空欄。人口はM22固定依存の人口経路を使い、2056年度以降を先行研究のTREND規則で延長。
- `python "$delivery/code/Render.py"` で年次表からオフライン比較HTMLを生成する。版を差し替える場合は固定入力とケース設定を取り替え、同じ出力スキーマで集計・描画を再実行する。
- 賃金・金利の研究経路を試す場合のみ、作業複製に `Optional_PriceWage.patch` を追加適用する。代表計算の差分とは別管理。

任意経路の起動確認を再現する場合は、賃金・金利パッチを適用した作業複製を用意し、Workの入力2表と `config/World_Growth_GS2022.csv` を同じ新規入力ディレクトリに置く。そのディレクトリと `config/Optional_Smoke.txt` をランナーに渡す。`WAGE_SMOKE` は賃金・資産・金利経路、`TRADE_GOV_SMOKE` は海外需要・為替・公共資本の接続確認。期間は2027〜2028年度。

Fの主設定が追加償還の照合で止まる場合は、研究条件の `F_LEDGER30`／`F_LEDGER50` を `config/Diagnostics.txt` から抽出し、代表設定と同じ入力・ランナーで実行する。出力の `F_Rebate_Annual.csv` と `F_Defer_Ledger.csv` を照合する。政策採用の判断には修正の適用条件と繰延の整合を確認する。
