# 再現方法

正式V1 `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1/`、Python 3.12.16と正式依存版を使用する。先行完走版 `9a01b68999bcad9a0da7094c6552f47bdbe030d5` の `Reproduce.md` に従い、新規実行先を準備する。先行版の `Prepare.sh` まで実行した後、以下を行う。Business Workの追加研究パッチは先行納品から回収し、能力分解の資料を参照した。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python "$delivery/Capital_Probe.py" "$runtime/stages/bank_cb"
python "$delivery/Fiscal_Probe.py" "$runtime/stages/bank_cb"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Batch.txt" "$inputs" 2
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Control_Jobs.txt" "$inputs" 1
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Period_Jobs.txt" "$inputs" 1
python "$delivery/Analyze.py" "$runtime/runs" "$runtime/logs" "$prior/Annual.csv" "$delivery"
```

十分な空き容量がある実行領域を使う。各並列レーンはGitの一時作業木を作る。今回の実行は、既存の正式セットアップから展開済みの固定依存を再利用し、研究ステージは別に複製した。並列実行で容量が不足した初回は停止し、一時実行領域を切り替えた。

STOCKは2035年に実質資本1兆円を期首ストックへ加える診断で、当年GDP・投資・金融勘定には直接計上しない。資本のその他数量変動として繰越検査に明示する。ORDERとINCOMEは2035年だけ中央政府の総固定資本形成につながる純固定資本支出、または家計向け現金給付の発生予算を名目1兆円増やす。一般財源の増分として既存の資金決済手続へ渡し、資金化・支払・未払は計算で判定する。

固定対照の列欠損はCSV・画面で空欄を維持する。生CSVの取得には実行原本または後続の保全工程が必要。

先行版と同じ会計・ソルバー検査を実行するには `python "$delivery/Audit_Fixed.py" "$runtime/runs" "$work" "$prior" "$delivery/Prior_Audit.csv"` を実行する。先行完走版の固定 `audit` 関数をそのまま使用する。期首ストックに対する実験固有の検査は `Checks.csv` を参照する。

固定JOINの総実質資本形成は、固定年次表の資本期末差・減耗・毀損・修理から逆算する。固定JOINのGDPデフレーターは固定名目GDP÷固定価格実質GDP。新規実行の値は計算原本の該当列を使用する。

実行時間を抑えた政府投資の独立30年ケースは `Order30_Jobs.txt`。資本診断と同じ条件の既存対照に対し、2035年の単独ショックから2045年までを評価する。50年出力のない短期ケースの2056年以降は表示対象外。

実行環境が再起動したため、完走済み原本を引き継ぎ、未完了の資本診断50年3施策と財政ショック2ケースを `Resume_Jobs.txt` で再開した。財政ショックの再開版は `Fiscal20_Jobs.txt` と同じ2045年終点。旧バッチの途中出力・ログは新規結果と区別している。
