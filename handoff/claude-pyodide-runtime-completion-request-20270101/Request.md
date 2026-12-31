# SPE｜Claude移管：Pyodide公開実行環境の残工程実装・引渡し
Status: REQUEST / OWNER AUTHORIZATION BY ISSUANCE
Date: 2027-01-01 JST
Repository: spe-flatvat/SPE
依頼書格納: work/chatgpt-handoff
成果格納: work/claude-handoff

## 目的
Version 1.0（初夢版）の中級実計算を早期追加する。ChatGPT Workの既存成果を継承し、標準SQの公開配信一式を完成させる。独立レビューや全面再実装ではなく残工程の実装担当として移管する。ChatGPT側との重複実装は行わない。

## 固定基準
- 当初依頼書: https://github.com/spe-flatvat/SPE/blob/17fb1a24bd0c95da5cd5e757df7ef323828b87f1/handoff/chatgpt-pyodide-runtime-separation-request-20270101/Request.md
- 正式Engine v7.0: https://github.com/spe-flatvat/SPE/tree/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate
- 最新累積成果: https://github.com/spe-flatvat/SPE/tree/4e022aec57d6673080e438732cfc2dc571ec6793/handoff/chatgpt-pyodide-runtime-separation-20270101/
- 先行実計算証拠: fa0e51f84180330fcfd3d020c76ab2965f7b1bf5（同ディレクトリ）
- 公開資産取得層: 8a3212c3d1ceed717d2ec510ec6f7326e62b889e / public-boundary/
- Worker入力接続: 25083b4b74dc268642056cd1fd1f10fae0f26483 / worker-boundary/
- 財政コード接続: 0bcea00f01b69b25144236a3980567872d08c93a / fiscal-public-edge/
- コア一括配置: 4e022aec57d6673080e438732cfc2dc571ec6793 / sq-core-batch/
- 既存v7公開接続: 06a6f7264a7e1cb83f3f1a203bee064dbda20bec / handoff/chatgpt-v7-public-execution-integration-20261231/pyodide/
- 正式公開接続資料: fe09cb5fd21de88af6df832cdb941cc21f6db590 / handoff/chatgpt-v7-main-install-finalization-20261231/
固定版から必要原本を自己回収し、引継ぎ対象の実バイトSHA-256・サイズを自ら照合する。先行PASSは既存証拠として維持し、自己検証と区別する。Ownerへの再提出要求や全面再検証は不要。

## 現状（ChatGPT Work報告）
共通ランナー監査依存・財政サブランナー保全依存を分離。隔離Chromiumで標準SQ 30年完走、正式固定値60/60許容差内、内部CSV107/107実バイト一致（fa0e51f8）。ただし当該構成の inputs.json は内部論理パス・ハッシュの公開適否未確定により自動承認レビュー拒否。再送していない。
その後公開ID・相対パス・固定出典・サイズ・SHA-256による取得検証層を実装。正式入力2点、財政コード1点、コア143点の計146点を隔離Chromiumで取得配置確認。最新149点・1,041,368バイトの固定納品照合PASS報告。最新構成での通期計算は未実施。残存固定Git原本参照、仮想worktree展開、動的参照の接続と公開配信一式の確定が未完了。

## 残工程
1. 最新累積成果と構築手順を再利用し、標準SQ経路の残存固定Git取得・仮想worktree・動的コード読込を既存公開資産取得層に接続する。共通取得・検証・配置処理を活用し、個別部分納品の反復や全面再設計を避ける。計算核・経済式・係数・収束・出力定義を変えない。
2. 公開配信台帳と実資材を確定。公開適否を確認した計算資産と必要な公開統計出典のみを配備し、内部ワークスペース情報、開発監査・引継ぎ・保全原本を配備しない。従来監査経路の原本検証・停止契約は維持。公開経路は固定版・サイズ・SHA-256検証、未登録・欠落・破損・版混在時停止。拒否済み台帳の再送、名称変更・符号化・別経路による拒否回避、ダミー証拠は禁止。公開可能な実行時相対配置は内部環境情報と区別する。
3. 公開ルートのみの隔離HTTP環境で、標準SQ・非労働成長0%・複合リスク・対日支払50%・R100、2026–2055年のChromium実計算を完成構成で実施。終了コード・STOP・実効設定・取得記録・年次CSVを保存し、正式固定値の実質GDP・実質家計可処分所得60値と内部CSV107点を比較する。先行最大差5.68e-14/1.14e-13兆円を参考に、新規差異を明示し許容差を緩和しない。変更経路の負試験と既存監査契約維持を確認。既存PASSの不要な反復は不要だが完成構成の通期確認は省略しない。
4. 公開仕様: Version 1.0（初夢版）、Engine v7.0基準の分離候補。第1グラフ実質GDP、第2グラフ実質家計可処分所得。標準SQ・0%のみを今回の実計算対象とし、他条件の対応を保証しない。N3純発行ゼロは政策目標で必達制約ではない。既存UI・固定外部依存・進捗・取消・エラーを再利用。F・N3・−0.5%拡張は今回対象外。Android/WebKit/Pages実配備は可能な範囲、未確認を明記。

## 成果引渡し
work/claude-handoff の handoff/claude-pyodide-runtime-completion-20270101/ に、公開配信一式（public/simulate/、必要資産または固定原本から再現可能な構築処理）、実装差分、配信台帳、実計算・照合証拠、Reproduce.md（RP-024配置先、依存、構築、Termux確認手順）、報告を格納する。実際に構築・動作確認した資材を引き渡し、報告だけで完了としない。固定Commitから再取得してサイズ・実バイトSHA-256照合を行い、外部固定資産は取得照合経路を別記する。CUSTODY PASSは実格納照合範囲のみ。公開資材と開発証拠は分離する。制約時は実成果を先行納品し、残工程と具体的STOPを明示する。RP-024担当への組込み情報を最終報告に含める。

## 境界
main書込み、正式公開、正式Acceptance変更、既存管理文書追記、Finding Close、DecisionLog更新、Freeze、Canonical化、HOLD解除、経済モデル改良、新規研究、ZIP、大容量bundle、Owner手動運搬、拒否操作再試行は禁止。M24 COMPLETED、RP-023／旧M19–25 HOLD、RP-024最新Owner裁定を維持。分離候補の正式採用はOwner判断。追加開始承認は不要（Owner発出後）。
