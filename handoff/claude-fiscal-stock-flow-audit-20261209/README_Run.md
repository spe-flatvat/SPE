# 実行手順（Claude 財政ストック・フロー精査）

依存: Python 3（標準ライブラリのみ）。実行は `python3 -I`（隔離）。

```
sh Code/Run_All.sh <C4.2 runtime> <capital-recovery fixed> <C4.2 fixed> <out>
```
1. `Extract_Fiscal_Inputs.py` — C4.2隔離実行の `gfs/*/Annual.csv` と `traces/.../C4_Fiscal_Trace.json` から3経路・3モードの財政入力を抽出
2. `Verify_Inputs_Against_Fixed.py` — 固定C4.2 Annualとの一致（810行）
3. `Run_Overlay.py` — 全変種のオーバーレイ（19,170行）
4. `Build_Bridges.py` — スコープ橋渡し、ストック・フロー橋渡し、N3内部比較、主要年表、モード差
5. `Build_Parameter_Basis.py` — パラメータ根拠（公的統計は2026-12-09にWebSearchで取得、URL付き）
6. `Analyze_Capital_Link.py` — 資本復旧系列との接続
7. `Verify_Fiscal.py` — 17項目の恒等式・境界・再現検証

入力となる C4.2 runtime は `Launch.py` の隔離実行（約565秒、並列2）で得た `scratch/<stamp>/runtime`。固定出力（C4.2 `cd7590c2…`、資本復旧 `5fa8272d…`）は読み取り専用で参照のみ。`Logs/` は実行ログ。
