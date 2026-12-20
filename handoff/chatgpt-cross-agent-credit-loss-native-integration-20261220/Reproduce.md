# 再現

先行家計統合 `ef1519c27b742180138c824f91d44868f60ff653` の再現手順で `source`、`workspace`、`stages/household`、固定家計・銀行納品の展開と固定結果を準備する。固定依頼書 `017855f0705aef69b1051e89449fae2a69bcef96`。下記は作業ルートから実行する。 `d` は本納品の絶対パス。

```bash
git -C source fetch --no-tags --depth=1 https://github.com/spe-flatvat/SPE.git \
  017855f0705aef69b1051e89449fae2a69bcef96 \
  716f6930a69c407bc55bbb74804ef798cf552ca3
git -C source archive 716f6930a69c407bc55bbb74804ef798cf552ca3 \
  handoff/claude-cross-agent-credit-loss-debt-treatment-20261220 | tar -x -C inputs
bash "$d/Code/Stage.sh" stages/household stages/loss
python3 "$d/Code/Verify_Inputs.py" "$PWD" "$d"
PYTHONPATH=stages/loss python3 -B "$d/Code/Test_Integration.py"
bash "$d/Code/Cases.sh" "$PWD" C1E1 loss-runs/C1E1
for c in C1E1D1 C1E1D2 C2E1D1 C2E1D2; do
  bash "$d/Code/Cases.sh" "$PWD" "$c" "loss-runs/${c}final"
done
bash "$d/Code/Cases.sh" "$PWD" C1E1D2 loss-runs/C1E1D2repeatfinal
for y in 2041 2042; do
  for seed in 8 -8; do
    SPE_LOSS_START_YEAR="$y" SPE_LOSS_START="$seed" \
      bash "$d/Code/Cases.sh" "$PWD" C1E1D2 "loss-runs/C1E1D2_y${y}_s${seed}final"
  done
done
bash "$d/Code/Off.sh" "$PWD" loss-runs/OFF loss
PYTHONPATH=stages/loss python3 -B "$d/Code/Analyze.py" "$PWD" "$d"
python3 "$d/Code/Summarize.py" "$PWD" "$d"
```

D1は既存H3と同じ現金決済で、国債表示と詳細台帳を追加する。D2はH3の有限信用配分に評価後資本のみ接続する。2026年は固定計算。観測で識別された期首資産負債は維持する。貸出の既存元本には未確認の発生年・満期・延滞区分を付さないため、当該旧元本に新規評価を加えない。将来・現在の法的消滅および政府債のグロス償還は確認できる契約がないため追加しない。

評価率は実行前に `Loss_Config.json` に固定した。政府・社会保障・金融部門の未払に0.9、企業に0.8、海外・譲渡済み対外債権に0.7、新規融資の識別済み延滞元本に0.5を置く。保有者が金融部門の識別済み引当だけが診断資本に反映され、他保有者の評価は明細に留まる。推定できない種類は未同定とし、回収可能額と引当額を空欄にする。期限・割引を加えたBS評価、全国銀行の実損予測、法的消滅の採用は対象外。2055年の感度は確定した額面と延滞残高を固定して回収率のみを変える。

年次帳簿の額面と回収は既存現金層に依存する。譲渡の原債権と現保有者の明細を同時に記帳する。識別できた貸出コホートは元本の発生・返済・延滞・期末を分け、未同定の既存元本は同じ相手先に対する独立行として記録する。国債のFINフローは発行仕訳と非FIN保有者の取引額の差で復元し、額面・債務総額・購入実行には変更を加えない。GOV単独とGOV＋SSの発行主体範囲を併記する。

反復の差分比較は家計・企業現金見込みを±8、与信初期値を両者+8とする。指定年の期首までは同一の主系列を再計算し、直前年の確定状態を照合する。確定値は従来許容で受理し、残差、取引、資本、政府発行、制約余地を比較する。範囲内の試験から解の一般的一意性は推定しない。

公開後の保全手順

```bash
git init --bare custody.git
git -C custody.git fetch --depth=1 https://github.com/spe-flatvat/SPE.git "$commit"
python3 "$d/Code/Verify_Custody.py" custody.git "$commit" "$d" \
  handoff/chatgpt-cross-agent-credit-loss-native-integration-20261220 Custody.csv
```

`commit` は固定納品Commit。後続の保全照合票は比較元ディレクトリの外に置く。照合対象のパス、サイズとSHA-256は `SHA256SUMS` で再確認できる。
