"""Verify cross-scenario transmission and extract N3's separate fixed reference."""
import csv
import hashlib
import io
from pathlib import Path
import subprocess


def assess(repo, generated):
    def load(name):
        with (generated/name).open(newline="", encoding="utf-8") as stream:
            return list(csv.DictReader(stream))

    def key(row):
        return tuple(row[k] for k in ("condition","path","risk_case","policy","year"))

    candidate = {key(row):row for row in load("Annual_candidate.csv")}
    annual = {name:{key(row):row for row in load(f"Annual_{name}.csv")} for name in
              ("VAT_OFF","OFF_FIXED","REF_FY20","CAPOFF","RATE1","RATE2","SUPPLY","REDEEM","ASSETS","SPLIT")}
    linkage = ("real_gdp_trn","investment_real_trn","capital_policy_stock_real_trn","tax_revenue_trn","pb")
    vat = {}
    for k, before in annual["VAT_OFF"].items():
        if before["vat_added_target_nominal_trn"] != "0.0":
            raise ValueError(("VAT OFF target", k))
        amount = float(candidate[k]["vat_added_target_nominal_trn"])
        if k[3] != "F" and amount:
            raise ValueError(("non-F VAT target", k))
        if k[3] != "F":
            for f in linkage:
                if abs(float(candidate[k][f])-float(before[f])) > 1e-8:
                    raise ValueError(("VAT non-F invariance", k, f))
        elif k[4] == "2055":
            vat[k[2]] = {f:float(candidate[k][f])-float(before[f]) for f in linkage}
    if not vat["BACKGROUND"]["investment_real_trn"] > 0 or not vat["BACKGROUND"]["capital_policy_stock_real_trn"] > 0:
        raise ValueError("VAT investment-to-capital transmission absent")
    recovery = {}
    for name in ("OFF_FIXED","REF_FY20","RATE1","RATE2","SUPPLY","REDEEM","ASSETS","SPLIT"):
        r = annual[name]
        recovery[name] = {
            policy: {
                "funding_binding_years":sum(int(row["funding_binding"] or 0) for k,row in r.items() if k[2:4] == ("COMPOUND",policy)),
                "repair_change_vs_capoff_real_trn":sum(float(row["repairs_real_trn"])-float(annual["CAPOFF"][k]["repairs_real_trn"])
                    for k,row in r.items() if k[2:4] == ("COMPOUND",policy)),
                "gdp_change_vs_candidate_2055":next(float(row["real_gdp_trn"])-float(candidate[k]["real_gdp_trn"])
                    for k,row in r.items() if k[2:] == ("COMPOUND",policy,"2055")),
            } for policy in ("SQ","F","N3")
        }
    if not any(r["funding_binding_years"] for r in recovery["OFF_FIXED"].values()):
        raise ValueError("Representative fixed-frame sensitivity did not exercise a funding constraint")
    pin = "ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714"
    path = "handoff/chatgpt-c4-3-household-correction-20261209/N3_Internal_Reference.csv"
    raw = subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])
    fixed = []
    for row in csv.DictReader(io.StringIO(raw.decode())):
        if row["mode"] != "AC01_AC07":
            continue
        k = row["condition"],row["path"],"BACKGROUND","N3",row["year"]
        if k not in candidate:
            continue
        v = lambda name:float(row[name])
        debt = v("debt_begin_trn")+v("SFA_trn")+v("new_cash_borrowing_trn")-v("cash_debt_redemption_trn")
        assets = v("assets_begin_trn")+v("asset_addition_trn")-v("asset_draw_trn")
        if max(abs(debt-v("debt_end_trn")),abs(assets-v("assets_end_trn"))) > 1e-8:
            raise ValueError(("N3 internal fixed ledger stock flow",k))
        gg = float(candidate[k]["gg_pb"])
        fixed.append(dict(row, source_commit=pin, integrated_background_gg_pb_trn=gg,
                          fixed_internal_pb_minus_integrated_background_pb_trn=v("PB_trn")-gg,
                          treatment="FIXED_REFERENCE_ONLY_NOT_ADDITIVE"))
    if len(fixed) != 90 or len({(r["condition"],r["path"],r["year"]) for r in fixed}) != 90:
        raise ValueError("N3 internal reference coverage")
    return fixed, dict(vat_F_2055_delta=vat, recovery_transmission=recovery,
        n3_internal_origin=dict(commit=pin,path=path,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))


def report(generated, evidence):
    import json
    checks = json.loads((generated/"Validation.json").read_bytes())
    parts = [
        "# SPE 共通統合実行基盤　段階B・C",
        "",
        f"統合候補 {checks['candidate_rows']} 年次、感度を含む {checks['annual_rows']} 年次を計算した。"
        f"C5分解 {checks['c5_rows']} 行、財政 {checks['fiscal_rows']} 行、"
        f"家計セル {checks['cells_checked']} 行を検証した。候補の世帯分布をCSVで添付した。",
        "",
        "### 代表経路の複合危機",
        "",
        "| 条件 | 成長経路 | 政策 | 2055年実質GDP | 累積損失 | 復旧年 | 2055年の復旧残高 |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    with (generated/"Summary_candidate.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            if r["risk_case"] != "COMPOUND":
                continue
            parts.append(f"| {r['condition']} | {r['path']} | {r['policy']} | "
                         f"{float(r['real_gdp_2055']):.3f} | {float(r['cumulative_gdp_loss_vs_background']):.3f} | "
                         f"{r['recovery_year'] or 'N/A'} | {float(r['backlog_2055']):.3f} |")
    parts.extend([
        "",
        "金額は兆円。損失は同条件・同政策のBACKGROUNDに対する2026–2055年累積。"
        "復旧年は最後の発災年以降で復旧残高が実質ゼロになる最初の年。",
        "",
        "### 伝達と資金制約",
        "",
    ])
    for event, delta in evidence["vat_F_2055_delta"].items():
        parts.append(f"- {event}のFは2055年に、VAT OFF比で実質GDP {delta['real_gdp_trn']:+.3f}、"
                     f"実質投資 {delta['investment_real_trn']:+.3f}、追加政策資本ストック "
                     f"{delta['capital_policy_stock_real_trn']:+.3f}、税収 {delta['tax_revenue_trn']:+.3f} 兆円。")
    for policy, data in evidence["recovery_transmission"]["OFF_FIXED"].items():
        parts.append(f"- OFF_FIXEDの複合危機 {policy} は資金制約 {data['funding_binding_years']} 年。"
                     f"CAPOFF比の2055年までの累積修復量差は {data['repair_change_vs_capoff_real_trn']:+.3f} 兆円。")
    breaches = checks['nominal_over']
    parts += [
        "",
        f"反復未収束は {len(checks['nonconverged_keys'])} 年次キー。"
        f"名目公費が資金室を1e-9兆円超えた記録は {len(breaches)} 年次キー。"
        "詳細は Validation.json を参照。",
        "",
        "### 計算上の境界",
        "",
        "- ITERATEは当年GDP連動cap・当年デフレータ・前年の必要額を再評価し、最大6回実行。最終反復まで進む場合は直前の修復量残差の2倍を実質公費へ換算し、数値上の余裕として控除してから事後の名目公費を検査。政策上の余裕率は使用しない。LAG感度では前年平時GDPとデフレータを固定して1回評価。年度内の発行参照枠を示す中央条件付き勘定は当年名目GDPを使用。BACKGROUNDの復興資金室0は当該ケースで復興計算を行わないことを示す。",
        "- REGIMEは前年R0バックログ基準。2026年は初期R0残高ゼロ。発災年は前年までの物理被害を反映し、R0解消翌年から平時枠へ戻る。現行資金枠で残った復旧遅延はレジームの判定に含まれない。",
        "- 公費の年度計上先は中央資本形成。中央・地方・社会保障の部門別とGGを出力した。GGには別の発行上限を課していない。枠は参照値、CAPOFFは必要額診断。未充当を歳出削減に転換していない。",
        "- N3内部勘定はC4.3の固定参考原本を3経路分表示し、同一キーの統合平時GGのPB差を併記した。統合危機時の内部勘定ストックは追加計算範囲外。内部基金を共通GFSへ合算していない。",
        "- 供給感度SUPPLYは固定C6/C7の供給余裕0.005と吸収率1.0の組合せ。F VAT25%は暫定比較設定。資本、人員、資材の共通制約を適用した。",
        "- 外生金利は中央期首利払・必要額を通じ復興資金室へ接続。固定GFSの期首残高と利息から各年の基準利率を割り戻し、中央借入利率だけに0/+1/+2ppを加える。復興資金室の必要額は資産取崩し前の赤字を基準とする。実債務、総発行、満期梯子、内生金利、本文未接続の人的資本・TFP改善はN/A。任意のA/C全4経路拡張と資金室10%余裕感度は実施範囲外。",
        "- 1セルNotebookの収集コードをWork実出力に適用し、期待ファイル・行数・完全キーから保全対象を確定した。Colab実機は未実行。",
        "",
    ]
    return "\n".join(parts)
