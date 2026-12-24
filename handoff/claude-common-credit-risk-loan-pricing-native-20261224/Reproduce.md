# Reproduce

環境：M22パッケージ（chatgpt-m22-integrated-runtime-20261224、SHA256SUMS検証済）、補完環境 Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1。

1. M22のstages/bank_cb を別ルートへコピー（元は不変）。`bash Code/native_overlay/Apply_Overlay.sh <COPY>`（Original_SHA256検証→Overlay.patch適用→expbank.py配置→Overlay_SHA256検証。本納品で新規コピーへ適用し6ファイル+expbank.pyのバイト一致を確認済）。
2. ケースを**逐次**実行（並列不可）。`Code/native_overlay/Run_Case.sh ROOT TAG [ENV=VAL…]`：
   - CR0: （フラグなし）
   - CRR: SPE_CR_RISK=ON
   - CRP: SPE_CR_RISK=ON SPE_CR_PRICE=ON
   - CR : SPE_CR_RISK=ON SPE_CR_PRICE=ON SPE_CR_HURDLE=ON
   - CR2: CRと同一（再現確認）
   ケース行：`X_TAG SQ COMMON NONE 1 BOTH 0 0 2055 A`（代表SQ・ROW none・2026–2055）。
3. 既存B0/B/BF/E/A/EAは前納品の固定成果（別ルートで同一手順にて実行済の出力を比較に使用）。
4. 集計：`python3 -I -B Code/analyze.py RUNS_DIR Results` → `python3 -I -B Code/checks.py Results/Checks.csv`。
5. 単体：`python3 -I -B Code/tests_cr.py`（72/72）、tests_eb.py（38/38）、tests_br.py（28/28）。
Raw CSV（各ケース約12MB×85ファイル）は外部保存せずローカルのみ。所要は各約2分。
