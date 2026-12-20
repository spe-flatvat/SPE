# 再現

依頼書 `df5e121235d9162970dc296e908f5e0f0229dc97`、銀行統合 `fc3ce4a7a2b8713fa0028c2f9160fd8c91f31a4d`、Claude `f0476f1c5d012cb2189a2ece3c8240066fae0340`、一次統計 `6d68061c02e6774647d1feda4aee35e91d0ce673` を使用。先行固定銀行納品の Reproduce.md に従い、同一実行環境の `source`、`inputs`、`workspace`、`bank`、`stages/bank` と固定対照 `bank-runs/C{1,2}E1L3` を準備する。以下は作業ルートから実行し、`d` は本納品への絶対パス。

```bash
git -C source archive f0476f1c5d012cb2189a2ece3c8240066fae0340 \
  handoff/claude-household-consumption-asset-choice-20261220 | tar -x -C inputs
bash "$d/Code/Stage.sh" stages/bank stages/household
python3 "$d/Code/Verify_Inputs.py" "$PWD" "$d"
PYTHONPATH=stages/household python3 -B "$d/Code/Test_Integration.py"
mkdir -p hh-runs
for credit in C1 C2; do
  bash "$d/Code/Cases.sh" "$PWD" "${credit}E1" "hh-runs/${credit}E1"
  bash "$d/Code/Cases.sh" "$PWD" "${credit}E1HBOOK" "hh-runs/${credit}E1HBOOKcoupon"
  bash "$d/Code/Cases.sh" "$PWD" "${credit}E1H1" "hh-runs/${credit}E1H1coupon"
  bash "$d/Code/Cases.sh" "$PWD" "${credit}E1H2" "hh-runs/${credit}E1H2coupon"
  bash "$d/Code/Cases.sh" "$PWD" "${credit}E1H3" "hh-runs/${credit}E1H3coupon"
done
bash "$d/Code/Cases.sh" "$PWD" C1E1H3 hh-runs/C1E1H3repeatcoupon
bash "$d/Code/Cases.sh" "$PWD" C2E1H3 hh-runs/C2E1H3repeatcoupon
bash "$d/Code/Off.sh" "$PWD" hh-runs/OFF household
python3 "$d/Code/Analyze.py" "$PWD" "$d"
(cd "$d" && sha256sum -c SHA256SUMS.txt)
```

2026年は固定アンカー。年次表の空欄は介入の対象外、未確定の翌年値、またはアンカー年の未実行項目。現金貯蓄は現金経常受取から経常支払と現金消費を控除し、旧債回収を入れた値も併記。資産交換と借入は経常所得に入れない。国債は期首、一次購入、二次購入、家計売却、家計償還、期末、直接利息を出力する。Observed 2025CY FoF値は対照情報であり、モデルの一次取得との定義差を保つ。累計は2027–2055年のフローのみ集計する。

固定納品Commitを空のbareリポジトリへ取得後、`Code/Verify_Custody.py` で納品領域とローカル原本を照合できる。保全レシートは固定納品の外に記録する。
