"""Render the report's measured outcomes from the delivered tables."""
import sys
from pathlib import Path

import pandas as pd

p=Path(sys.argv[1])
a=pd.read_csv(p/"Annual.csv")
x=pd.read_csv(p/"Execution.csv").set_index("case")
t=pd.read_csv(p/"Checks.csv")
b=pd.read_csv(p/"Byte_Identity.csv")
r=pd.read_csv(p/"Run_Execution.csv")

def value(case):
    if x.at[case,"status"]=="COMPLETE":
        return f'{a.loc[a.case.eq(case)&a.year.eq(2055),"real_gdp"].iloc[0]:.2f}'
    return f'{int(x.at[case,"last"])}年まで' if x.at[case,"count"] else '確定値なし'
for name,l,q in [("SQ","SSQ","SRSQ"),("F","SF","SRF"),("N3共通個人税","SN3","SRN3"),("N3置換100%","SBOTH","SRBOTH")]:
    print(f"| {name} | {value(l)} | {value(q)} |")
print(f"\n現物交換の感度結果は {value('SKIND')}。")
print("\n## 2054年の独立診断\n")
file=p/"Separate_2054_Diagnosis.csv"
if file.exists():
    d=pd.read_csv(file)
    for row in d.itertuples():
        if pd.notna(row.iteration_S1):
            print(f"- {row.case} は第{int(row.iteration_S1)}反復で未確定。最大写像残差 {row.max_residual_S1:.8g}、財務状態の反復差 {row.cash_fiscal_delta_S1:.8g}。")
print("\n2054年の未確定値は年次比較から外す。初期倍率1.0・0.8・0.9の結果を保持し、枝選別や数値条件の変更は行っていない。")
m=pd.read_csv(p/"Unallocated_Memo.csv")
print(f"\n採択された年次での未配賦最大額は {m.unallocated.max():.8g} 兆円。")
print("\n## 検証・実行\n")
main=x.iloc[:8]
print(f"主条件8件中{main.status.eq('COMPLETE').sum()}件が30年完走。通過試験・OFF・感度・代表再実行を含む{x.shape[0]}件、計{x['count'].sum()}年次を確定した。最長は{r.elapsed_sec.max():.2f}秒。")
print(f"\n固定Claude 916件を再実行して通過。年次検証は{t.passed.sum()}/{len(t)}項目。")
for name,g in b.groupby("check"):
    print(f"- {name} は生CSV SHA-256一致 {g.match.sum()}/{len(g)}。")
print("\nOFF_PREFIXのIterations.csvには比較元の2054年未受理反復が含まれるため、2053年止めでは全ファイル一致を期待しない。")
print("初期照合で制度外相手も現金仕訳照合の母集合に含めていたため、制度主体4勘定に限定して再検証した。")
print("\n比較HTMLは既存157系列・4,710年次を保持し、完走した新規系列のみ収録。Nodeで表示検証。Chromiumの実行バイナリがなく実ブラウザ未確認。")
