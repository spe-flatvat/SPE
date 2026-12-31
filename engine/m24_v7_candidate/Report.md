# SPE Engine v7.0｜main格納用最終資材

正式採用原本は `41f11002c4629b8753d29b519f4144f3f080845a`。Owner裁定レシートは `62ef3516e5cc2b7c3332abb7debb5446c4e61d10`。独立検算はClaude固定報告 `01827768a64b899ac1a9da32101719894b5e9166` を参照。

最終比較UIは実質GDPと実質家計可処分所得の2グラフ。初期値0%、−0.5%への切替あり。名目GDP・名目所得など既存比較データを保持したうえで、実質所得だけを追加した。照合は `UI_Verification.md`。

採用時のmain格納対象180点を基に、計算資材・固定入力・依存を含む実行コア160点のSHA-256を照合した。旧M24は基底 `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1/` を参照する。新設先は既存手順の `engine/m24_v7_candidate/`。main差分は追加182点、変更・削除0点。追加180点の配置は `engine/m24_v7_candidate/` を接頭辞として `Main_Install_Manifest.csv` に列挙し、同じディレクトリへ格納する台帳2点（`Main_Install_Manifest.csv`・`Main_Install_SHA256SUMS.txt`）のサイズ・SHAは納品側で照合する。台帳の `accepted` は採用固定版、`delivery` は最終納品版の同じ相対パス。生CSV650点の保全先は採用原本の `data/Raw_Index.csv`。

Ownerは `Main_Termux.md` で隔離worktreeを作り、資材の照合、stage差分確認、commit、通常push、remote main固定版の事後照合を実施する。Business Work・RP-024への接続は `Publication.md`。再計算・独立再検算・Android実機・正式公開は本工程の実施対象外。
