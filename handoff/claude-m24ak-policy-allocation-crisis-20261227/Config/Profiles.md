# 実行条件（タグの意味）

政策の設定はM24ajと同じ（`2aa1e965` の `Config/Profiles.md`）。`c`はPZ（平時）／BG／TW／NA（南海）／CP、`p`はSQ／F／N3。

| タグ | 内容 | 表・画面での名前 |
|---|---|---|
| AK_M_c_p | 本線：M24aj本線＋Fの増収配分の接続（現金の範囲） | M |
| AK_AC_c_F | 本線＋還元を政府の義務として計上（未払は家計の請求権） | AC |
| AK_ACS_c_F | AC＋未復旧がある年は配分を停止 | ACS |
| AK_CS_c_F | 本線＋未復旧がある年は配分を停止 | CS |
| AK_FZ_c_N3 | 本線＋N3の消費税を未復旧がある年は凍結 | FZ |
| AK_FZE_c_N3 | 本線＋N3の消費税をイベント翌年だけ凍結 | FZE |
| AK_PS031_CP_p | 本線＋復旧の公費割合31% | PS031 |
| AK_OFF_x | M24ajの x と同じ条件（新しい切替なし）。回帰 | - |
| AK_MT_CP_N3 | 支払い機構の確認：N3の経路に規定の原資2兆円を置く。**政策値ではない** | - |

## 追加した切替（すべて既定は未設定）

| 切替 | 値 | 意味 |
|---|---|---|
| SPE_F_ALLOC | CASH／ACCRUAL | 2036年以降、前年の広基化の純増収を償還50%・還元50%に配分 |
| SPE_F_ALLOC_SUSPEND | BACKLOG_OPEN | 年初に未復旧の資本がある年は配分を繰り延べる |
| SPE_RISK_PUBLIC_SHARE | 0.31（今回追加）／0.75 | 復旧の公費割合。未設定は0.5 |

併せて `SPE_F_REBATE=ON SPE_F_REBATE_BASIS=BROAD_DIRECT` を使う（既存）。
