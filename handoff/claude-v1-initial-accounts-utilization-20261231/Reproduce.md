# 再現手順

1. 299e0905 の段階（CapitalPrice.py / InitialAlign.py / NativeDebtRoll.py を含む）を複製し、code/BaseAccount.py と code/AgentYear.py を置きます。
2. settings/jobs/*.txt を段階の jobs/ に置きます（code/jobs.py は前回の m1・mf から同じ行を作ります）。
3. code/run.sh m1 m2 d1 d2（1計算は約1.5〜5分、2並列）。
4. python3 -I -B code/analyze2.py、続けて code/build3.py。
5. 描画確認は code/render.py（Chromeが必要）。

パスは作業環境のものです。環境に合わせて書き換えてください。

| jobs | 内容 |
|---|---|
| m1 | SQ・F・N3の再構成版(I_)と修正後(C_)、スイッチ未指定のSQ(P_SQ)、2075年度まで |
| m2 | 同じ6版を2056年度で終える30年版 |
| d1 / d2 | 原因の切り分け診断(D_)、SQ、2075年度まで |
