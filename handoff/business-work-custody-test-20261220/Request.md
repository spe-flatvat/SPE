# SPE Business｜限定成果引渡し・保全試験

Status: OWNER-AUTHORIZED / LIMITED ENVIRONMENT TEST
Date: 2026-12-20
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff

## 目的
Business Standard Workの実行環境からGitHubアプリを介した成果格納、固定納品Commitからの事後取得、実バイト照合までを一往復で確認する。既存の基礎環境・読み取りPASSは維持し、再試験しない。

## 実施
1. Linux/Pythonで小規模なMarkdown成果原本を生成する。例として sum(range(1,101)) を実行し、実測結果を記載する。
2. 原本の実バイトSHA-256とサイズを算出する。
3. GitHubアプリ経由で work/chatgpt-handoff の handoff/business-work-custody-test-20261220/Result.md に新規格納する。既存ファイルがある場合は上書きせず停止する。原本の受け渡し経路を明記する。
4. 納品Commitの完全SHAを確定し、Linux環境で当該固定Commitから原本を事後取得する。生成原本とのSHA-256・サイズ・バイト一致を確認する。
5. 固定URL、Commit、双方のSHA-256・サイズ、取得経路、照合結果をチャットで報告する。全条件成立時のみCUSTODY PASSとする。

## 権限と制約
Ownerが本依頼をBusiness Workに発出した時点で、上記Result.mdの新規格納に必要な限定書込み・commitのみ承認する。main変更、既存成果変更、PR、merge、force push、追加ブランチ作成は禁止。別の書込み経路への無断切替は禁止。ZIP不要。SPEモデル再計算、既存PASS再試験、Premium変更、Codex Cloud整備、正式Acceptance・管制変更は行わない。
書込み不能または原本受け渡し不能の場合は具体的制約と到達点を報告し、既存PASSを維持する。追加の管理文書は不要。
