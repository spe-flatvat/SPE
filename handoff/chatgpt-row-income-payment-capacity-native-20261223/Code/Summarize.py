"""Summarize delivered results without counting an unaccepted year as an outcome."""
from pathlib import Path
import sys
import pandas as pd

out=Path(sys.argv[1])
a=pd.read_csv(out/"Annual.csv")
x=pd.read_csv(out/"Execution.csv").set_index("case")
tests=pd.read_csv(out/"Checks.csv")
b=pd.read_csv(out/"Byte_Identity.csv")
r=pd.read_csv(out/"Run_Execution.csv")
for label,l,q in [("SQ","RSQ","RRSQ"),("F","RF","RRF"),("N3共通個人税","RN3","RRN3"),("N3置換100%","RBOTH","RRBOTH")]:
    def val(case):
        if x.at[case,"last"]==2055:
            return f'{a.loc[a.case.eq(case)&a.year.eq(2055),"real_gdp"].iloc[0]:.2f}'
        return f'{int(x.at[case,"last"])}年まで' if x.at[case,"count"] else '確定値なし'
    print(f"| {label} | {val(l)} | {val(q)} |")

n=len(x)
full=x.status.eq("COMPLETE").sum()
nmain=x.loc[["RSQ","RF","RN3","RBOTH","RRSQ","RRF","RRN3","RRBOTH"]].status.eq("COMPLETE").sum()
print("\n## 実行・検証\n")
print(f"主条件8件のうち{nmain}件が30年完走。主条件・感度・代表再実行・OFF・代表AUDITの{n}条件のうち{full}件が完走し、確定は計{x['count'].sum()}年次。別途、受取源の8主条件比較のため固定規則の追加AUDITを{(r.case.str.startswith('AUD_')).sum()}件実行した。初期例外の2件は上記の再試行前の起動。最長は{r.elapsed_sec.max():.2f}秒。")
print(f"\n固定Claude 853試験。年次検証{int(tests.passed.sum())}/{len(tests)}項目が通過。")
for key,g in b.groupby("comparison"):
    print(f"- {key} の生CSV SHA-256一致 {g.equal.sum()}/{len(g)}。")
k=x.loc[["RRBOTH","RR08","RR09"],"last"]
focus=a[a.case.isin(["RRBOTH","RR08","RR09"]) & a.year.eq(2041)]
print("\n## N3置換100%・現金15の初期値感度\n")
if len(focus):
    print("| 初期条件 | 2041年元本返済 | 2041年承認 | 2041年投資 | 最終確定年 |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for row in focus.itertuples():
        print(f"| {row.case} | {row.principal_nfc:.5f} | {row.approved_nfc:.5f} | {row.I_firm:.5f} | {int(k.at[row.case])} |")
else:
    print("どの初期値も2041年を確定できなかった。")
print("\n全初期値を個別に実行し、GDP順による枝選別は実施していない。未確定試行は別のCSVに保存。")
print("\n比較HTMLは旧151系列・4,530年次を保持し、完走した新規系列のみ追加。全系列・指標の表示をNodeで確認。Chromium起動用コマンドの実体バイナリがなく、実ブラウザは未確認。")
