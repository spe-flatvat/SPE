# RP-024 Version 1.0 公開候補統合記録

2026-12-29 JST｜RP-024 PENDING / PUBLICATION PREPARATION

- 正式main：`5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1`、`engine/m24_v1/`。
- 確定計算：`21882d6961c67abf0a6af2b65a1ef1c31611d02d`、生CSV：`b89f42059660db3952b0901e191f758e4749a551`、保全：`f1520fc5b5185c7c0daf0a30d9ddcc26b72e6d38`。
- 裁定：`de4b0200f1d6c2261f214e209b114692a9111ef5`。公開承認とは別。
- 旧公開候補の構成・政策本文・バナーを維持。比較HTMLを正式本線と限定100%感度へ切替、旧B0表示を正式値として流用しない。
- 公式年次CSV1,620行は最終候補年次CSVの対応行と全項目一致。本線・感度900行、B0対照720行。公開比較の名目GDPは固定生CSVのVolume_Measure_Annual.gdp_nominal（2027〜2055）、2026年はKernel_ON_Annual.gdp_nominal。30系列×29年について実質GDP、実質・名目市場消費も公式年次CSVと照合。社会保険料等の補足はKernel_ON_Annualの列による。カーネル内部real_gdpと固定価格real_gdp_constant_priceを混同しない。
- 初級比較：`public/compare/index.html`。初期表示は仮置き。2027〜2055年累計、実質・名目、発生・現金、残高・フローを区分する。
- 上級：`docs/SimulateAdvanced.md`、`public/docs/SimulateAdvanced.html`、`public/docs/SPE_QuickStart.ipynb` を正式engineへ切替。NotebookのColab実環境による全実行未確認。旧B0のLinux実行を新Notebookの実行証明にしない。
- 中級：別担当 `public/simulate/index.html`。この更新ではその配下に変更を行わない。実ファイル接続は担当納品後確認。
- この作業は文書・公開UIの切替であり、新規30条件実計算、全生CSVの独立検算、正式公開承認ではない。RP-023／旧M19–25 HOLD維持。

## 今回の動作確認

- 比較JS：条件選択（24本線＋6感度）、26指標、年次表生成をNode.jsの模擬DOMで確認。Chromium実画面は実行ファイル不在で未確認。
- Notebook：全コードセルの構文、固定台帳読取（代表3条件）、固定Configの起動経路を確認。現環境のPython・NumPy・pandas・SciPyは指定版一致。GitHubへの直接Git取得はTLS証明書エラーで停止したため、新版Notebookの全セル実行・実計算は未実施。Colab実環境も未確認。

## 回収・中断作業再実行（追補）

2026-12-29 09:55:06 JST：固定依存437原本照合、LinuxのNotebook標準実行（RUN_CALC=False）、同じ正式Configの代表3条件実計算が完了。生CSV319/319サイズ・SHA-256一致、GDP年次最大差0。比較HTML 23,400値独立照合PASS。詳細は[回収・再実行報告](receipts/V1_Recovery_Execution_Report_20261229.md)。Google Colab実環境、実ブラウザ表示、中級接続は未確認。

## Version 1.0文書表記・C3承認裁定反映（追補）

2026-12-29 10:04:05 JST：C3贈与税40%のOwner裁定（2026-12-27 11:09:53 JST、RP-024-C3-GIFT-20261227-110953）及び指定更新日を反映。公開対象15文書（README／公開トップを含む）についてMarkdown・HTML各15件のVersion 1.0及びLast Updated: 2026-12-27を統一。C3概要・税率区分・本文及び施策比較の贈与税未定義記述を修正。相続税30%及び既に反映済みのC3消費税標準移行経路（2026-12-27 09:58:05 JST、RP-024-C3-TAX-20261227-095805）、その他の政策規則・計算データは変更していない。公開承認前の候補である。

## 上級Notebook実計算ONの限定補完・実行（追補）

2026-12-29 14:34:21 JST：初回の新規隔離環境では既定requirementsの導入及び固定437原本照合に成功したが、固定財政源のExcel読取時に `ModuleNotFoundError: No module named 'openpyxl'` を確認しSQ・F・N3全件exit=1。正式mainの依存定義は未改変のまま、利用者向けNotebook及びLinux案内に実績環境と同一の openpyxl 3.1.5／et-xmlfile 2.0.0 の導入を追加した。Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0は指定版のまま。修正版のNotebook全コードセルをLinuxで順次実行（RUN_CALC指定のみTrueに切替、実行コードは他に変更なし）、437固定源照合、代表SQ/F/N3のexit=0（209/215/191秒）、最終GDP比較セルまでPASS。浮動小数の表示上の最大差5.684341886080802e-14兆円、生CSV319/319全件は固定台帳のSHA-256・サイズと完全一致。既存確定原本・政策規則・正式mainに変更なし。Colab実環境、ブラウザ実画面、中級接続は未確認。Chromium本体の追加取得もHTTP 403により失敗。

- [初回停止ログ](receipts/V1_Notebook_ON_First_Attempt.log)（上位実行終了判定）
- [補完後全コードセル実行ログ](receipts/V1_Notebook_ON_Fixed.log)
- [319件独立照合台帳](receipts/V1_Notebook_ON_SHA256_Verification.csv)

## Pyodide中級入口接続（追補）

2026-12-29 16:33:41 JST：担当Workの軽量配信候補固定Commit `b239de79a62f175cbaae57faf094a74dacd49ebd` を参照し、README・公開トップから `public/simulate/index.html` への相対リンクを接続。入口自体は固定Commitから取得し、Distribution_SHA256.csv記載のサイズ6590 B・SHA-256 `8d42bb53999c613734f8232c6b5ed95a7269fb0e56c7b62e42ff110489d9075f` と自己照合一致。担当報告の620ファイル全件CUSTODY PASSは担当側結果であり、本作業で全件を再取得・再検証したものではない。配信資産・計算アダプタ・正式モデル・入力・確定計算値は変更なし。

担当報告：GitHub配信385ファイル51,903,956 B、実行時外部取得14ファイル43,227,830 B、初回リソース本体約95.2 MB（総通信量そのものではない）。最新Chromium代表2条件の計算497.5秒（標準SQ）／538.4秒（改変F）、初期化・依存取得各19.9秒。ネイティブとの数値・構造同等性未達、最新WebKit完走・実機・全30条件・GitHub Pages配備未確認。初級COMPAREの確定値閲覧導線・READ及び上級を維持した。中級の正式公開可否は別途Owner判断。RP-024 PENDING／RP-023・旧M19–25 HOLDを維持。
