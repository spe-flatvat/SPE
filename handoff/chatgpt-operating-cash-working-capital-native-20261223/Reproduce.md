# 再現

固定入力は依頼 c881762bf9f3af88a849faed53a293f5c3cf6026、Work 506bf48840a48e815b696f361a064cd738b83ae1、ROW 81ee12e2b4892bb6fef81c2ee1ce973ad9e6e732、Claude 1bf078516c21d283a9daa19c5da976a5f3556b49 と e03ebe49eb5227ece938e0d6482ca8ad6edf8836。

固定Workの Reproduce.md に従って企業資金計画実装までの別ステージを作り、同じ固定 M21 依存と投資財価格を置く。ランナーの固定 fiscal-source.git は実行ルートと workspace の両方から参照できるパスに置く。Code/Native.patch を bank_cb ステージへ適用する。Code/StagedNFC.py、workingcap.py、opcash.py を同ステージへ置き、既存の contract.py を利用する。

```bash
patch --fuzz=0 -p1 -d "$root/stages/bank_cb" < Code/Native.patch
cp Code/{StagedNFC,workingcap,opcash}.py "$root/stages/bank_cb/"
PYTHONPATH="$root/stages/bank_cb" python -B Code/Test_StagedNFC.py
bash Code/Run_Cases.sh "$root"
python -B Code/Collect.py "$root/runs" "$prior/Results" Code/Cases.csv "$out"
python -B Code/Build_HTML.py "$prior/Comparison_Standalone.html" "$out/Annual.csv" "$out/Comparison_Standalone.html"
```

Case名をランナー末尾に列挙すると該当ケースだけを起動する。既存の実行出力は別ディレクトリに避ける。固定Claude営業現金納品の tests_prev、tests_plan、tests_intl、tests_ext、tests_row、tests_contract、tests_wc、tests_oc を各1回実行する。比較HTMLは先行期中納品の Test_HTML.py で検証する。

保全は空bareへ対象コミットを取得し `python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で集合、サイズ、実バイトSHA-256を照合する。
