# 再現手順

固定Work `73bc878fe4c00d0fda068fac2730950023f0463f` の Reproduce.md に従い、先行固定入力と `stages/loss` を作成する。固定Workの Stage.sh で `stages/bank_cb` を新規に組み立て、今回の納品を指す環境変数 `DELIVERY` に絶対パスを設定する。作業ルートで次を実行する。

```bash
patch -d stages/bank_cb -p1 < "$DELIVERY/Code/AgentYear.patch"
patch -d stages/bank_cb -p1 < "$DELIVERY/Code/NativeDispatch.patch"
cp "$DELIVERY/Code/CashDelivery.py" stages/bank_cb/
previous=handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220
base=workspace/handoff/rp024-b12-12-integrated-full-series-20261219
export SPE_BANK_CB=M1
bash "$previous/Code/Cases.sh" "$PWD" C1E1D2 runs/BASE
bash "$previous/Code/Cases.sh" "$PWD" C1E1D2 runs/REPEAT
bash "$previous/Code/Cases.sh" "$PWD" C2E1D2 runs/C2Sensitivity
SPE_S1_INTERVENTION=EXPORTS bash "$previous/Code/Cases.sh" "$PWD" C1E1D2 runs/EXPORTS
SPE_S1_INTERVENTION=INVESTMENT bash "$previous/Code/Cases.sh" "$PWD" C1E1D2 runs/INVESTMENT
SPE_S1_CASH_DELIVERY=DIAGNOSTIC bash "$previous/Code/Cases.sh" "$PWD" C1E1D2 runs/CashWedge
python3 "$DELIVERY/Code/Analyze.py" runs "$base" results
(cd "$DELIVERY" && sha256sum -c SHA256SUMS.txt)
```

介入年は2027年のみ。輸出は既存比率を25%にし、投資は既存の通常投資承認枠を50%にする。どちらも2028年まで追跡する人工介入で、政策条件に使わない。診断候補は識別済み購入の当年現金決済を履行の保守的な代理とする。期首アンカーは固定のため、2026年の市場・帰属内訳は空欄で表示する。収束許容は前段のまま。

2049年の限定再試行は、上記の現金履行診断に `SPE_S1_DELIVERY_RETRY=DAMPED` を加え、出力を `runs/CashRetry` に変更する。問題年のみGDP試行値を能力以下に保ち、反復ステップを減衰させる。反復の判定式・許容・上限は同一。出力完了後に集計を再実行する。診断が途中停止した場合、ランチャーは非ゼロ終了し、その年より前の確定出力を残す。
