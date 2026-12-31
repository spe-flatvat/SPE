# SPE｜Engine v7.0 main格納最終資材確定・Owner Termux引渡し
2026-12-31 JST / Owner承認済み / Work
## 固定基準
- 正式Acceptance・v7.0・main格納承認 62ef3516e5cc2b7c3332abb7debb5446c4e61d10
- N3・UI裁定 68c4d60af1943e5e55b81ca1500348feceda0bac
- 採用候補 41f11002c4629b8753d29b519f4144f3f080845a / handoff/chatgpt-v7-final-execution-20261231/
- 既存main 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
- Claude独立検算依頼 0b017d8a39a8c4b886d2a7e9cab0694c5be0ef6e。Claude固定報告は work/claude-handoff の handoff/claude-v7-final-independent-20261231/ から自己回収し完全SHAを記録。
## 作業
1. 採用済み180点、既存Main_Install_Manifest.csv、Main_Termux.mdを再利用。計算エンジン・入力・依存・代表6ケースの数値を変更しない。変更前後の計算資材SHA一致を確認。再計算・新規研究・独立再検算不要。
2. 最終比較UIを2グラフ（第1実質GDP、第2実質家計可処分所得）、0%初期値、−0.5%切替に変更。Claude独立集計の所得定義・デフレーターを固定原本から確認し全180年次を照合。発生主義所得であること、単位・基準年を明示。既存名目GDP・所得等のデータを消さず公開接続互換性を維持。N3純発行は目標、未達を開示。F還付未実行・債務増加、外貨600無較正・還流OFF、消費の物価指数依存を説明。順位誘導禁止。Engine v7.0表記を整える。Android実機未確認なら明記。
3. main格納対象の完全なファイル集合、配置先、追加/変更/削除一覧、SHA-256・サイズ台帳を確定。既存M24の保存方針と既存Main_Termux.mdに従い、対象外ファイルを変更しない。配置先に曖昧さがあれば既存正式構成を優先し破壊的上書きを避ける。生CSV650点は固定保全参照を維持しmainへ重複格納しない。固定依存・実行コードの欠落なしを確認。
4. Owner Termux向けにコピペ可能な手順を作成。/storage/emulated/0/Documents/SPE を既存リポジトリとし、git fetch、main基底確認、作業ツリー状態確認、固定handoff取得、対象資材のSHA検証、指定パスのみ配置・stage、差分確認、commit、通常push、remote main SHA確認、固定版から再取得して原本SHA照合まで。既存未コミット作業を消さず、必要なら専用worktreeを使用。force push/reset --hard/clean禁止。基底不一致・対象外差分・SHA不一致は停止。Ownerが実行するまでmain変更禁止。手順を隔離環境で可能な範囲で試験し実pushはしない。
5. Business Work/RP-024向けに最終main予定配置、比較データスキーマ、Pyodide/Notebook接続情報を固定納品。公開環境の実差替えは別工程。既存の公開承認条件を維持。
## 納品
work/chatgpt-handoff / handoff/chatgpt-v7-main-install-finalization-20261231/ に最終資材（個別ファイル）、Report.md、Main_Termux.md、Main_Install_Manifest.csv、SHA256SUMS.txt、UI照合結果、公開接続資料を格納。既存原本は固定参照を再利用できるがOwnerが一括取得できる手順を提供。固定再取得でサイズ/SHA一致確認。ZIP禁止。利用枠逼迫時は軽量成果・手順を先行固定し未完明示。追加開始承認不要。main書込み、正式公開、Freeze、RP-023/旧M19–25 HOLD解除、RP-024 PENDING変更禁止。
