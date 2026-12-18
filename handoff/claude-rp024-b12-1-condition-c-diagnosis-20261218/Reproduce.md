# B12-1 再現手順（ネイティブ再実行は行わない。固定台帳の再集計）

環境: Python 3.13、pandas、numpy。実行約3秒。ネットワークはリポジトリ取得のみ。

1. リポジトリを取得（読み取り）: `git clone https://github.com/spe-flatvat/spe.git spe && cd spe && git fetch origin work/chatgpt-handoff work/claude-handoff main`
2. 入力ルート `IN/` に固定Commitのフォルダを `git archive` で展開（名前は下表のとおり）。
   | IN/ 下の名前 | Commit | フォルダ |
   |---|---|---|
   | T5 | 15845e17ac8a7af3274d75662b5246eadc05a52d | handoff/rp024-b11-5-corrected-integration-20261218 |
   | Tfix | 3357cf16337a575635fbfd8dbcb4204b20fb874e | handoff/rp024-b11-4-integrated-full-series-20261218 |
   | B113 | 8e3ac9bd030403e68df8d290a34cbf175df55be1 | handoff/rp024-b11-3-capital-reproduction-20261217 |
   | B112 | a590a95ce94869bcc0b5464014f6e32b1f08e4df | handoff/rp024-b11-2-capital-sensitivity-20261217 |
   | b111 | 36969610f527a84b3f754653bf37cdfd99d9ac14 | handoff/rp024-b11-1-capital-evidence-20261217 |
   | B105 | e841d10f4fe7cec66b3bd996be29101a9c3ab445 | handoff/rp024-b10-5-integrated-full-series-20261216 |
   | B9 | 9ce5e961a153a96f6ee30fc6cec694d63d44e377 | handoff/rp024-b9-integrated-full-series-20261216 |
   | GD | d00008405a6d0f133a56aed5e5765ba052951100 | handoff/claude-rp024-gdp-structure-diagnosis-20261215 |
   例: `mkdir -p IN/T5 && git archive 15845e17…:handoff/rp024-b11-5-corrected-integration-20261218 | tar -x -C IN/T5`
3. 分析: `python3 -I Code/Analyze.py IN Results`（寄与度・版比較・感度・統計比較・検証 `Checks.csv`・`Input_Receipts.csv`）
4. 入力の実バイト照合: `python3 -I Code/Verify_Inputs.py spe Results/Input_Receipts.csv Results/Input_Verification.csv`
5. 原本対応表: `python3 -I Code/Verify_Sources.py spe Results/Source_Correspondence.csv`

納品済みRun/Analyze/Integrate/Compare/Seal等のコードは使わない。入力はすべて固定Commitのblobと同一バイト（Input_Verification.csv 59/59）。
Manifest.csv と SHA256SUMS.txt は自己を列挙しない。Manifest.csv は台帳（Manifest.csv・SHA256SUMS.txt）を載せず、SHA256SUMS.txt は Manifest.csv を載せる。
