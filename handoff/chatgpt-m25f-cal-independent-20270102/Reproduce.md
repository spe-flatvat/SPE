# CAL独立実行手順

固定依頼は 7b6e6ce8661eb7cd4b6b842897a40e836aee3d2c。CALは 0e8087c24c95abad7710f27a2e2a03da3defcfc1、CANDソースは ddc41a6dc861d81174cc5e618e814e7e4414f5c6、既存独立検算は f84a94ef9c45144893dc8e9f65a509d9e53315b2。前回正式v7.0基底を再利用し、実行環境はPython 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。

1. 先行Workの正式ランナー・依存437点とCAND組立を再利用する。先行 Check_Stage.py でCANDのstage.diff一致を確かめ、別の実行ルートの stages/bank_cb に複製する。WorkのM-25f Reproduce.mdを参照。
2. CAL固定版のManifest.csvに対し、code/M25E.py、差分、設定および比較資料を確認。複製中のM25E.pyだけをCAL固定原本に置換する。Verify_Raw.pyは変更が当該ファイルだけで、差分本文が固定差分と一致し、CALの経済設定差がSPE_M25E_SPLITとSPE_M25E_DELTAに限られることを検証する。
3. M-25eのcode/Run_Cases.shを同じM22パッケージ・v7.0入力で用い、settings/Executed.txtを渡す。CAL12、OFF6、HBS1、住宅償却感度4。スレッド各1、最大8並列。元の正式環境の作業キャッシュは読取用に共有し、ステージと出力は実行ルート内に分離する。
4. Verify_CAL.pyに実行ルートのruns、先行WorkのIndependent_Annual.csv、CAL固定資料ディレクトリ、出力先を渡す。先行Workの生CSVと比較するOFF/HBSおよびその他の原本の検証はVerify_Raw.py、ワークブックと診断表の検証はVerify_Diagnostics.py。比較表の差は同じ政策・非労働成長率・リスク条件で取る。
5. 固定版の発出済み原本と異なる生CSVは個別格納する。サイズとSHA-256が一致する既存原本は固定参照経路を索引に記録する。


実行補助は Run_CAL.sh。settings/Executed.txt は固定設定を抽出した実行順の記録。
