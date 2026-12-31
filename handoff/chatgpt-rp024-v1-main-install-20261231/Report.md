# RP-024｜初夢版 main格納準備報告

main基準は `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74`、採用資材は `8ed95499f09014ca104a1d924013627eaacbc051`。固定版から44点843,522バイトを再取得し、サイズ・SHA-256を手元原本と照合した。台帳自身の同一性も固定版の実バイトで確認した。

配置済みの `payload/` は39点826,719バイト。既存構成を踏襲しREADME・docs・policies・proposals・publicの同名パスへ配置する。除外する5点はManifest.tsv、SHA256SUMS.txt、Review_Targets.md、Termux.md、Verification.md。Gitの隔離インデックスで実配置し、追加8、変更30、同一1、削除0。全対象が固定原本とバイト一致し、差分38点は配置マップの範囲内。公開用リンクの変更は不要だった。Engine・計算原本・workflow・既存管理文書の差分は0。

mainの `.github/workflows/static.yml` はmain pushでGitHub Pagesへ `./public` のみを配信する。[公開URL](https://spe-flatvat.github.io/SPE/)への応答はHTTP 200。Pages設定APIはHTTP 404で、管理設定の取得はできなかった。配備経路は既存workflowと公開URLの観測に基づく。新バージョンの配備はOwnerのpush後に確認する。

中級は公開対象外の案内のみ、COMPAREは正式6条件の組合せと既存切替を維持、上級は固定環境・Colab未検証の案内を維持。Androidで残る確認は [Termux.md](Termux.md) を参照。RP-024 PENDING。Workによるmain commit/pushなし。
