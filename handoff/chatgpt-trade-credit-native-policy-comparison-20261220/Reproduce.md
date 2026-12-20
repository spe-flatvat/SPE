# 再現

固定の前回Workの Reproduce.md に従い、銀行・中銀統合ステージ、前回S1〜S4差分、M21ランタイムおよび固定財政リポジトリを準備する。今回の2本のpatchは前回Workの全差分適用後の `stages/bank_cb` に順に適用する。新規の Python モジュールは同ステージにコピーする。依存バージョンは Python 3.12、NumPy、pandas、SciPy、openpyxl。

```bash
patch -d trade/stages/bank_cb -p1 < "$DELIVERY/Code/AgentYear.patch"
patch -d trade/stages/bank_cb -p1 < "$DELIVERY/Code/NativeDispatch.patch"
cp "$DELIVERY/Code/"{WedgeSolve,NativeTrade,trade_credit}.py trade/stages/bank_cb/
cp "$DELIVERY/Code/Bracket_Upper.txt" trade/upper.txt
PYTHONPATH=trade/stages/bank_cb python3 -B "$DELIVERY/Code/Test_Integration.py"
bash "$DELIVERY/Code/Launch.sh" REPRO2 BRACKET2 MAIN D1 D5 D30 C2 REPEAT
python3 "$DELIVERY/Code/Collect.py" trade/runs results /path/to/previous/CashWedge
```

作業親ディレクトリから実行し、`trade` は先行作業ルートと同構成にする。集計の末引数は前回Workの生出力で、`Kernel_ON_Annual.csv` を含む。独立検査では前回固定納品の Results/CashWedge/SQ_Diagnostic_Annual.csv も参照できる。REPRO2は前回方程式、BRACKET2は現金限定・楔分離、MAIN/REPEATはC1の2日診断と再実行、C2は処理順序感度、D1/D5/D30は2049年までの個別日数診断。

2日は、固定Claudeの診断で1日枠と5日以上枠の間にあり、部分的に拘束する条件として事前に選定した。売手承諾・リスク許容は民間の感度用仮定。枠の計算に前年の同じ取引分類の注文額を使う。2049年の楔上限344.639兆円は固定SQ C1の同年の識別済み国内向け購入の総注文額。現在の試行への同額の適用は探索上の上限で、全状態での上界の証明ではない。

民間の条件付注文試行は別の `trade2/stages/bank_cb` に上記ステージを複製し、`Code/Contingent` の2本のpatchを適用する。固定依存は同じものを参照する。`SPE_TRADE_DAYS=2 SPE_TRADE_CONTINGENT=1 SPE_TRADE_SOLVE=BRACKET SPE_TRADE_UPPER="$(cat trade/upper.txt)" SPE_S1_CASH_DELIVERY=DIAGNOSTIC SPE_BANK_CB=M1` で、固定銀行M1の `Cases.sh trade2 C1E1D2 trade2/runs/CONTRACT` を呼ぶ。期首債務と条件未同定請求は保持し、新規に売手承諾を仮定した民間国内注文のうち未履行分だけを確定前に支払台帳から外す。

2053年の限定再試行はMAINと同条件で `SPE_TRADE_SOLVE_YEARS=2049,2053` を追加し、出力を `trade/runs/LATE` にする。人工介入はMAINの信用条件に `SPE_S1_INTERVENTION=EXPORTS` または `INVESTMENT` を追加し、対応する名前で出力する。

2053年分離を含む30年代表再実行はLATEと同じ環境変数を設定し、出力を `trade/runs/LATE_REPEAT` にする。集計は確定年次CSVに加え、試行を時系列順に最大800行の個別CSVへ分割する。試行の要約丸めは表示のみで、確定判定は元の浮動小数点値で実施する。
