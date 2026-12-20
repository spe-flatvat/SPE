# 再現

固定依頼書 `f1873510170223d0436d1314f959aaae2d45e36d`。固定Work `8d64c5347aeddfacff22c8b8e914b1f322be17fe`、その保全票 `faf9a50c5c673a5d99c172e66d25e7df04496dac`、固定Claude `c13112f09b9da991f834e5cc19a666bffb5b5290`。

固定Workの Reproduce.md の依存と手順で `source`、`workspace`、`stages/loss` を用意する。両納品の固定原本を `inputs/handoff` にディレクトリ単位で展開する。先行銀行・家計の各納品も固定WorkのGit木から同様に展開する。以下の `d` は今回の納品絶対パス。作業ルートから実行する。

```bash
bash "$d/Code/Stage.sh" stages/loss stages/bank_cb
python3 "$d/Code/Verify_Inputs.py" "$PWD" "$d/Results/Input_Verification.csv"
(cd inputs/handoff/claude-bank-central-bank-liquidity-20261220 && python3 -B Code/tests.py)
PYTHONPATH=stages/bank_cb python3 -B "$d/Code/Test_Native.py"
SPE_BANK_CB=   bash "$d/Code/Cases.sh" "$PWD" C1E1D2 bank-cb-runs/C1OFF
SPE_BANK_CB=M1 bash "$d/Code/Cases.sh" "$PWD" C1E1D2 bank-cb-runs/C1M1
SPE_BANK_CB=M1 bash "$d/Code/Cases.sh" "$PWD" C2E1D2 bank-cb-runs/C2M1
SPE_BANK_CB=M2 bash "$d/Code/Cases.sh" "$PWD" C1E1D2 bank-cb-runs/C1M2
python3 "$d/Code/Analyze.py" "$PWD" "$d"
(cd "$d" && sha256sum -c SHA256SUMS.txt)
```

M0は固定D2。M1は配当を発生時に資本から控除し、後日の支払は負債の解消として処理する。準備代理残高を動かす既存現金を元取引別に表示する。M2では確認情報を入力できないため施設ドローは全件ゼロ。この追加コードはモデルの適格性・実行枠を推定しない。市場売却と準備の区分は既存有限市場ルートを使用する。C1 M2は施設ゲートを通した代表再実行を兼ねる。C2 M2も同じ入力条件でゲートの戻り値がゼロに固定される。

`claude_cb_liquidity.py` は固定Claudeの純関数の再利用版。ネイティブの同名 bank_credit との名前衝突を避けるため未使用 import 1行を除いた。Claude22件の試験は固定版そのものに対して実行する。M3は確定経路上の係数・金利感度であり、別の政策経路の内生計算ではない。

保全は空のbareリポジトリへ固定Commitを事後取得し `Code/Verify_Custody.py BARE COMMIT LOCAL PREFIX RECEIPT` を実行する。保全票は固定Commitの自己参照を避け、納品ディレクトリの外に生成する。
