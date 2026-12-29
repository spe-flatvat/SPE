# Pyodide公開候補 回収記録

**原本回収・独立照合完了／GitHub保全は部分納品**

依頼 4e6af1ba0f7f809bcb6d0b3f7628d191d87bf448。Personal Work生成コミット 66467888ff2cad04cc0b1b6ea14f9bab033e10a3、bundle前提 ecfc811914974213e81f502ebf0c6c2b5791200c。

添付・Library原本のbundle 138,178,902バイト、SHA-256 1521de0c8fd41bb652b69f47dde641ac6543ebbd1db794e07642fd2d8a19a14f はOwner提示値と一致。git bundle verify と隔離リポジトリへの取込み成功。生成コミットの追加3,924ファイルを読み、536,369,587バイトのパス・サイズ・SHA-256を独立算出。SHA256SUMS記載3,923件は全件一致。残る1件は台帳自身で、独立期待ハッシュはなく実測値を Recovery_Ledger.csv に収録。Asset_Inventory.json の論理入力6,236行は内容アドレス先のサイズ・SHA-256に一致。添付 Report.md は生成コミット内と実バイト一致、7,650バイト、SHA-256 3d40851d4012d80c561826c25acce429fa2e78727bb760acec24e28e25d67a72。

確認したhandoff頭 7fdf2d7d0f70e35d7cbb521075306086809b23c3 に対し、回収対象パスの重複0。直接Git pushのドライランは書込み認証を取得できず停止。認証済みGitHub接続のblob作成では、必須SciPy wheel（13,477,451バイト）がbase64転送時のMCP 16 MiB上限でHTTP 400。したがって成果全体の固定版保全は未完了。Report.mdのみ成果原本として先行格納し、残る3,923パスと入口 handoff/rp024-v1-publication-candidates-20261227/public/simulate/index.html は今回未格納。bundle原本は添付・Libraryに保持。Recovery_Ledger.csv のパスは生成コミット内の原本パス。

数値・構造同等性未達。追加実計算、main書込み、正式公開は行っていない。RP-024 PENDING、RP-023／旧M19–25 HOLD。
