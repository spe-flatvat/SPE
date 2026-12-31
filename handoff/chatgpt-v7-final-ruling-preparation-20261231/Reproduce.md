# 裁定後の6ケース実行手順

候補は b2b14e967b7ed37d994f504fbdddd1e70c6ab78c の handoff/chatgpt-v7-final-integration-20261231。M24基底は 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1。Python・パッケージ版は正式M24の指定を使用。以下のパスは絶対パス、新規作業領域を指定する。裁定値は環境変数 F_DECISION と FX_DECISION に設定する。選択肢はFがBASEまたはLEDGER、外貨がBASEまたはRECYCLE。準備コマンド自体はコード複製と設定生成のみ。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
(cd "$ruling" && sha256sum -c SHA256SUMS.txt)
bash "$ruling/code/Prepare.sh" "$candidate" "$prepared" "$F_DECISION" "$FX_DECISION"
bash "$m24/run.sh" setup "$runtime"
mv "$runtime/stages/bank_cb" "$runtime/stages/bank_cb_official"
cp -a "$prepared/bank_cb" "$runtime/stages/"
(cd "$runtime/stages/bank_cb" && sha256sum -c "$prepared/Stage_SHA256SUMS.txt")
bash "$m24/Run_Cases.sh" "$m24/M22" "$runtime" "$prepared/Representative.txt" "$candidate/inputs" 2 | tee "$runtime/Batch.log"
```

各ケースの終了コード及び2055年度までの受理を確認。Fで F_REPAY_MEMO_REALLOCATION_REQUIRED が出た場合は予定を丸め込まず、停止ログ、期首預金、予定額、源泉年別台帳を保全する。年次公表データとHTMLは書込み可能な候補コピーに対し既存 code/Publish.py を実行。正式採用の裁定番号・選択済み設定・差分のSHA-256を新しい納品に記録し、HTMLの版名をその納品に合わせる。R100、非労働成長0%／−0.5%、複合リスク、本線50%を揃える。年次・残差・F繰延の整合とN3外貨勘定を照合し、独立検算に渡す。候補納品側の Publication.md と Main_Termux.md を新固定版に合わせる。

今回の短期FX確認は、候補設定のZERO_N3を複製し、END=2029、ケース名をFX_OFF_N3／FX_ON_N3とした。SPE_RESEARCH_END=2055を維持。両方にFXパッチを適用したステージを用い、ONのみに SPE_RESEARCH_FX_RECYCLE=ON を指定。今回の照合は code/Verify.py に既存F研究のrawディレクトリ、今回のrawディレクトリ、FX差分を適用した作業ステージ、書込み先の4引数を渡す。
