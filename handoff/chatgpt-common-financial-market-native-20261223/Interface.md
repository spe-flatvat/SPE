# 共通市場の挿入点

SPE_COMMON_FINANCIAL_MARKET=ONで NativeGov.clear が Claude finmarket の run_round と bank_underwrite を使用する。SPE_HH_ASSET=ON と既存候補A・S1・ROW識別会計が前提。2026年は既存の固定起点。

家計の政府債希望と識別済み手元資金は NativeHHAsset と既存市場から、企業注文と枠は既存市場から受け取る。従来の家計、企業、銀行の順序で承認目標を出す。保険・年金の制度保全と引受は既存の残余枠見積りを使用する。銀行は既存 NativeCredit と NativeChoice が貸出・既存対外債権取得・国債を同じ容量内で審査した結果の国債承認額を受け取る。預金残を銀行の引受余力として扱わない。

承認目標は当年求解に入り、実発行は既存の cap_issue と既存FCEが一回記帳する。finmarket の資産・負債構成は当年発行の妥当性検査に使用する。追加の貸出、証券引受枠、現金移転記帳は行わない。既発国債の移転は既存 NativeAsset で発行と区別する。株式・外貨証券の未識別執行はゼロ。配分順序は今回の固定診断を継承し、実証較正や正式採用は行っていない。

政府発行・買い手別承認と銀行審査を Government_Market、Credit_Choice、Capacity_Choice に出力する。試行内の配分は純関数で、採択後だけ既存年次反映を行う。追加列は common_issue_unplaced、common_preapproved_bank、common_nfc_cash。
