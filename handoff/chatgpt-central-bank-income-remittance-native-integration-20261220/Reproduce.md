# 再現

固定依頼fcbc347、先行fa1bacd、Claude 59167fcを取得し、固定入力一覧 Data/Verified_Inputs.csv と照合する。先行納品の手順で `workspace`、`source`、`stages/pension` を構成し、先行納品を `pension`、今回を `cb`、Claudeを `inputs/handoff` に展開する。

1. `bash cb/Code/Stage.sh stages/pension stages/cb`。
2. 先行P2の各フラグを固定値に設定。E2、R2、STANDARD、L3、G1、K3、P2および `SPE_FIN_BOJ` を使用。
3. `SPE_CREDIT_CHOICE=C2 SPE_CB_INCOME=J2B SPE_CB_SETOFF=DIAGNOSTIC bash cb/Code/Run.sh "$PWD" DIV cb-runs/C2J2B`。C1、J1、J2も対応するフラグで実行。C2J2Bを `cb-runs/REPEAT`、C2の空フラグを `cb-runs/OFF` に実行する。
4. `python3 -I -B cb/Code/ClaudeTests.py`、`PYTHONPATH=stages/cb python3 -B cb/Code/TestNative.py`、`python3 -B cb/Code/VerifyOfficial.py`、`python3 -B cb/Code/VerifySources.py`、`python3 -B cb/Code/Audit.py`。公表PDFは同一バイトのものを使用する。数値許容は既存の1e-8、価格1e-12。T15の0.2億円は変更していない。

Manifest.csvは自身とSHA256SUMS.txtを除外し、SHA256SUMS.txtは自身を除外する。事後取得は目録を含む全原本を対象とする。
