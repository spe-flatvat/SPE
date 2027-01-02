# M-26m 納品の事後取得・照合記録

対象：固定 commit `d883c512f8be1953c329a35d2b99e65bd82c83dc`（`work/claude-handoff`）。

新しい clone（blob を必要時取得）から取り出し、`code/verify.py` で照合した。自己検査であり独立検算ではない。

|対象|件数|結果|
|---|--:|---|
|納品ファイル（Manifest）|10,846（711,066,434 bytes）|不一致・欠落・余剰なし|
|参照する固定原本（commit と path）|2,280|欠落・不一致なし|
|Raw_Index の行|12,948（うち保存分 10,692）|不一致なし|

照合時点の `main` は `2170f2b094aa92dae913ebd73828c9d9905c2fcc`、`work/chatgpt-handoff` は `9ed3fa7e02a97b6b76415ad2f0dc88ed36e02506` で、本作業による変更はない。
この記録ファイルは上の固定 commit の後に追加したため、Manifest に含まれない。
