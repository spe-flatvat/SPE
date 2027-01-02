# M-26b 固定納品の照合記録

- 固定成果 Commit: `e5f5ed34a957ecdb80b8458a37c79540b4ee5826`(branch `work/claude-handoff`、親 `1a89e7facf4f6cbb3e7a6d77c5b38fd7617788f2`)
- 方法: 新しいクローンで上記 Commit を取得し、`code/verify.py` で実バイトのサイズと SHA-256 を照合。
- 結果:
  - 納品 2,613 ファイル、178,082,574 bytes。不一致 0、欠落 0、余分 0。
  - 固定原本の参照 1,294 件。不一致 0。
  - `Raw_Index.csv` 3,136 行。納品内の原本の不一致 0。
- 本ファイルは照合後に追加した記録で、`Manifest_SHA256.csv` の対象外です。最新 Commit で `verify.py` を実行すると、本ファイル1件が「extra」と表示されます。
- main は変更していません(`2170f2b094aa92dae913ebd73828c9d9905c2fcc`)。
