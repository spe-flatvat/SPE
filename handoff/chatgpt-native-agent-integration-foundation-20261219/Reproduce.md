# 限定再現

Python 3.12.16、pandas 2.2.3、NumPy 2.3.5、Git。REPOに固定コミットを取得し、MAINを2d168a8bc17e6879d3fa1614e0159568514729c6のdetached作業ツリーとする。

- M213は0c860ffa43dc6ea78fe3f2af31c4a92e4bf65aeaの handoff/claude-m21-3-storage-candidate-check-20261219/
- AGENTはb52d4dbf61f8f27f252443294d713f1b7e6f7164の handoff/claude-common-economic-agent-foundation-20261219/
- BASEは2812582f56f0e9e2cf564cf3c00732934c14c6dbの handoff/rp024-b12-12-integrated-full-series-20261219/

```sh
(cd "$AGENT" && sha256sum -c SHA256SUMS.txt)
mkdir -p "$W/replay/Data"
cp "$AGENT/Data/Opening_Balance_Sheet.csv" "$AGENT/Data/Household_Income_Cells.csv" "$W/replay/Data/"
python3 -I "$AGENT/Code/run_all.py" "$BASE" "$W/replay"
sh Code/Run_Connected.sh OBSERVE "$REPO" "$M213" "$MAIN" "$BASE" "$AGENT" "$W/native-work" "$W/results"
N="$W/native-work/native/native/B113_reallocation__C_NEGATIVE_M05"
python3 -B Code/Test_Connection.py "$AGENT" "$N/Annual_BASE.csv" "$N/Fiscal_BASE.csv"
sh Code/Run_Connected.sh OFF "$REPO" "$M213" "$MAIN" "$BASE" "$AGENT" "$W/native-work" "$W/off"
```

初回は空の作業領域を使用。OFF検査は同一完了済みネイティブ出力を再利用する。共有ネイティブ評価でF/N3と内部VAT補助も走る。台帳と照合対象はSQ30年次だけ。キャッシュは納品外。
