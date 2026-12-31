# 再現とClaude研究との接続

## 固定入力

- 正式V1 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 の engine/m24_v1。
- 先行Work f0aac312cfef9bd18917c1fc031fc4a0a6fb1a8a の handoff/chatgpt-v1-demand-investment-calibration-20261231。ステージ構築は同梱 Reproduce.md の Work_Stage、Structural_Patch、Investment_Patch の順。既存結果を回収できる場合は対照の再実行を省略する。
- 先行CSVの保存点 bc167370719ad22c9e188c3485afe4cc5a966f86。集計に実際に使う対照4件の表を、Work固定 Raw_Index.csv のサイズ・SHA-256と照合する。
- Claude afde6dba0e223bbcac651aa4153086ea9d772729 の handoff/claude-v1-endogenous-investment-growth-20261231/code/Growth_Patch.py。6,607バイト、SHA-256 551267d0bf784c8326dafb945328a6d0dcfb1217ffbf74fe300a84c545c4b19f。固定MANIFEST.csvと照合済み。

## 実計算

`pkg` は正式V1パッケージ、`work` は先行Work納品フォルダ、`out` は今回納品、`base` と `trade` は別の新規実行ルート。`claude` は固定Claude納品フォルダ、`prior_runtime_root` は照合する先行原本の親ディレクトリ。Pythonの要件は先行Workの手順に従う。初期会計、投資・融資条件、外生経路の変更は加えていない。輸出注文入力期間は2075年度まで必要。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for cfg in N3_Factorial Price_Trade50 Price_Trade30; do
  bash "$pkg/Run_Cases.sh" "$pkg/M22" "$base" "$out/config/$cfg.txt" "$work/inputs" 2
done

# trade は先行Workステージの別複製
python "$claude/code/Growth_Patch.py" "$trade/stages/bank_cb"
for cfg in Integrated50 Trade_Only_N3 Integrated30 Import_Off; do
  bash "$pkg/Run_Cases.sh" "$pkg/M22" "$trade" "$out/config/$cfg.txt" "$work/inputs" 2
done

python "$out/code/Analyze.py" "$work" "$prior_runtime_root" "$base" "$out" --import-runtime "$trade"
python "$out/code/CalibrationDiagnostics.py" "$prior_runtime_root/finalrun/runs/X_NEW50_SQ" "$out/data"
```

個別ドライバの終了値と受理最終年を読み、欠損した年度を補間しない。30年はアンカー後30期の2056年度を終点とし、2055年度もHTMLに掲載。先行Raw_Index.csvの `runtime` を先行原本保全ディレクトリの復元時にもフォルダ名として維持する。本ターンでは、先行実行領域に残った原本を索引照合した。

## 統合時の係数と照合

| 係数 | 研究値 | 入力・作用点 |
| --- | --- | --- |
| SPE_STRUCT_PRICE | 0.08 | 前年度の片側希望需要超過率を30%で上限処理し、年次対数デフレーター上昇率に反映 |
| SPE_STRUCT_EXPORT_ELAST | 0.198561 | 外部基準価格に対する国内デフレーターの比を負のべき指数で輸出注文へ反映 |
| SPE_IMPORT_ELAST | 0.266 | 同じ相対価格比を正のべき指数で当年の輸入含有率へ反映、比率上限0.6 |
| SPE_DEMAND_INVESTMENT_WEIGHT | 0.5 | 先行Work値。投資意図の入力に使う |

SPEの輸入含有率は、実証研究の非燃料実質輸入量とは定義が異なる。既存の外貨決済比率 SPE_RESEARCH_IMPORT_FX は別経路。価格比に既に為替や転嫁を織り込む構造をClaudeが納品した場合には、国内デフレーター／基準経路から実際の相対価格の定義に合わせ、同じ価格変動を重ねて適用しない。賃金・実質所得・需要の係数はClaude側の固定成果に従い、今回の設定は価格・貿易の入力欄だけを上書きする。Growth_Patchが統合先に入っている場合、再適用せず設定だけを読み込む。

集計結果は政策別の Annual_SQ.csv、Annual_F.csv、Annual_N3.csv、差分は Annual_Differences.csv に記録する。統合先でも各スイッチOFFの対照、三政策の共通条件、30年・50年の重複区間、受理残差・GDP・相手勘定・信用実行を照合する。基準年の新しい会計入力が作成された場合、価格・貿易係数のみを変えた試験と基準年だけを変えた試験を別々に評価する。

統合側で既存ジョブ定義を利用する場合は `config/Calibration_Overlay.env` の3項目を最後に重ねる。価格のみ・貿易のみの診断では `config/N3_Factorial.txt` と `config/Trade_Only_N3.txt` の作業条件を参照する。輸入OFFの比較は、Growth_Patch適用後に `SPE_IMPORT_ELAST=0` としたSQの2026–2030年度を、先行Workの固定SQと照合する。

`Price_Trade_Retry.txt` と `Integrated_Retry.txt` は、N3の試行で負の企業預金が続いた際の数値診断。対応する `base` と `trade` でそれぞれ起動する。Anderson履歴長だけを5から12へ変更した。残差・資金制約・受理条件は同じ。別の結果に到達した場合は受理範囲の値を照合し、同一経路であるかを確認してから比較表を読む。

実行環境が切り替わり先行対照原本の作業コピーが消失した場合は、照合済みの固定チェックポイント 6d45536b225852ef889c94777f34ac6185079743 の data を `--prior-checkpoint-data` に渡す。先行対照と既存の要因分解・輸入OFF照合を再計算せず引き継ぎ、新規原本から最新結果を取り込む。
