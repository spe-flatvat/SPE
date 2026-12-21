# 再現

固定Work `989a56b7bee9ce656465adbc649eea965fa7bf22` のステージを準備し、Code/AgentYear.patchを適用する。Code/f_base.pyをステージにコピーする。Claude固定 `2366f6f3f3d54a86519cf61a9d8a9a9427cc0b90` の配布物をSHA256SUMSで照合してCode/tests.pyを実行。

```bash
patch --fuzz=0 -d stages/bank_cb -p1 < result/Code/AgentYear.patch
cp result/Code/f_base.py stages/bank_cb/
cp result/Code/Run.sh .
PYTHONPATH=stages/bank_cb python result/Code/Test.py
SPE_F_MED_DIAGNOSTIC=ON SPE_MED_INPUT_SHARE=.46 bash Run.sh F MAIN
SPE_F_MED_DIAGNOSTIC=ON SPE_MED_INPUT_SHARE=.59 bash Run.sh F HIGH
SPE_F_MED_DIAGNOSTIC=ON SPE_MED_INPUT_SHARE=.46 bash Run.sh F REPEAT
SPE_F_MED_DIAGNOSTIC=ON SPE_MED_INPUT_SHARE=0 bash Run.sh F OFF
python result/Code/Collect.py runs /path/to/fixed/Results result/Results MAIN
python result/Code/Collect.py runs /path/to/fixed/Results result/Results HIGH
python result/Code/Compare.py /path/to/fixed/Results result/Results
```

固定対照は上記WorkのResults。共通税源 `651b3cee24750bcf535567f3ff7a265b4b7ac7de`、Claude共通税 `759be74940a11faf7210f672d655cc7bd72d7f4f`、一次統計 `6d68061c02e6774647d1feda4aee35e91d0ce673`、正式本文 `ed36668086af97f1b7cb43f86f694adab86c3b32` を参照する。
