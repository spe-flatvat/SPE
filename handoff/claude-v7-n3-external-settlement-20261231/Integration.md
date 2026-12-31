# Plusへの差分統合

| 項目 | 内容 |
|---|---|
| 変更ファイル | `stages/bank_cb/NativeROWFunding.py`、`stages/bank_cb/Research_Closure.py` |
| 差分 | `code/FX_Recycle.patch` |
| 適用順 | 正式V1のセットアップ → Plus `00f6ea50` の `Integrated.patch` → 本パッチ |
| 適用確認 | 上の順で `--fuzz=0` のまま適用でき、実行に使ったファイルと一致 |
| 競合 | 同じ2ファイルを `Integrated.patch` の後に変えた版があれば、手で確認 |
| スイッチ | `SPE_RESEARCH_FX_RECYCLE=ON`（未設定＝変更なし、ほかの値はエラー） |
| 依存 | `SPE_RESEARCH_FX` と `SPE_RESEARCH_ROW_FX_STOCK` を使う設定でだけ働く |
| 条件 | 外貨枠600兆円を「手元の外貨残高」と定義する場合に限る（Report 6節） |

## 適用コマンド

```bash
patch --batch --forward --fuzz=0 -d "$runtime/stages/bank_cb" -p1 < code/FX_Recycle.patch
```

## 固定期待値（切替ON、2075年度まで）

| ケース | 融資否認の年数 | 2075年度の実質GDP | 2075年度の輸出未収 |
|---|---:|---:|---:|
| N3 0%（R_N3） | 0 | 372.5 | 220 |
| N3 −0.5%（RM_N3） | 0 | 267.2 | 241 |
| SQ・F | 基準と同じ | 375.0 / 375.2 | 262 / 263 |

詳しい値は `results/Summary.csv` と `results/Annual.csv` です。
