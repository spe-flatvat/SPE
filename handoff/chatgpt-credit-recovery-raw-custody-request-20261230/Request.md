# SPE｜信用回復研究・生CSV原本追加納品及び保全依頼

Status: OWNER-REQUESTED / LIMITED ARTIFACT HANDOFF
Repository: spe-flatvat/SPE
対象固定Commit: f5384cb069b51712d6b2437bf8cdc3a8a488da8a
対象: handoff/claude-v1-credit-recovery-research-20261230/

## 目的
先行研究で実際に生成された30年・50年計算の生CSV原本を、実行環境の消失前に回収・保全する。既存41ファイルのCUSTODY PASSは維持する。

## 実施事項
1. Raw_Index.csvを基準に、現存する生CSV原本を回収する。既存原本を優先し、再計算は要求しない。
2. 原本ごとのケースID、相対パス、サイズ、実バイトSHA-256を記録し、既存索引と照合する。
3. 生CSVを個別ファイルとして work/claude-handoff の既存納品ディレクトリ配下に追加格納する。ZIPは使用しない。容量・転送制約があれば分割コミット等の可能な経路を利用する。
4. 固定納品Commitから事後取得し、原本との実バイトSHA-256一致を確認する。対象件数、成功件数、欠落・不一致、取得経路、固定Commitを報告する。
5. 格納不能な原本は対象と理由を明示し、可能な個別引渡し経路を提示する。再生成物を既存原本と混同しない。

## 範囲制限
新規実装、追加計算、既存検算の再実施、正式採用、main変更、DecisionLog更新、Freeze、HOLD解除は対象外。外貨支払能力の仮定は研究条件のままとし、正式採用しない。RP-023／M19–25 HOLD、RP-024 PENDINGを維持する。

## 納品
work/claude-handoff に生CSV、照合台帳、簡潔な補完報告を格納し、固定Commitとリンクを提示する。CUSTODY PASSは事後取得・原本SHA-256一致を確認した範囲に限定する。未完了範囲は明記する。
