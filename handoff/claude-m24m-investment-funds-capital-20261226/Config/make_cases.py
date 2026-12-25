"""M24m case table and job lines.  make_cases.py  (from the delivery root).  Base environments are read from the M24l job lines."""
import csv
base = {}
for l in open("../claude-m24l-row-settlement-trade-credit-20261226/Logs/jobs.txt", encoding="utf-8"):
    t, p, *env = l.split(); base[t] = (p, env)
A = ["SPE_INVEST_EXCLUDE=RETAINED,NONCASH,LEGACY_ROOM"]
PK = dict(Q="SQ", F="F", N="N3")
# tag prefix, base prefix, extra env, policies, profile, label
V = [("MMG", "MLB", A + ["SPE_INVEST_MAINT=DOMESTIC"], "QFN", "MAIN", "主候補＝未払留保・非現金受取・承認なし枠を除外＋自社施工分の更新を下限"),
     ("MMX", "MLB", A, "Q", "STRICT", "限定対照＝3項目除外、更新の下限なし"),
     ("MMA", "MLB", A + ["SPE_INVEST_MAINT=ALL"], "Q", "FLOOR_ALL", "対照＝3項目除外、更新需要の全額を下限"),
     ("MMR", "MLB", ["SPE_INVEST_EXCLUDE=RETAINED"], "Q", "SINGLE", "単独＝未払留保だけ除外"),
     ("MMN", "MLB", ["SPE_INVEST_EXCLUDE=NONCASH"], "Q", "SINGLE", "単独＝非現金受取だけ除外"),
     ("MML", "MLB", ["SPE_INVEST_EXCLUDE=LEGACY_ROOM"], "Q", "SINGLE", "単独＝承認なし枠だけ除外"),
     ("MMF", "MLF", A + ["SPE_INVEST_MAINT=DOMESTIC"], "QFN", "ROW_BOND", "主候補＋ROW債の現金引受"),
     ("MMW", "MLW", A + ["SPE_INVEST_MAINT=DOMESTIC"], "QFN", "WAIVER", "主候補＋引受ハードル免除"),
     ("MMU", "MLU", A + ["SPE_INVEST_MAINT=DOMESTIC"], "QF", "EPS1", "主候補｜価格反応1（名目固定）"),
     ("MMM", "MLM", A + ["SPE_INVEST_MAINT=DOMESTIC"], "QF", "M05", "主候補｜成長−0.5%"),
     ("MMV", "MLB", ["SPE_INVEST_EXCLUDE=RETAINED,LEGACY_ROOM", "SPE_INVEST_MAINT=DOMESTIC"], "Q", "SINGLE", "追加対照（事後）＝非現金受取は残し、他の2項目を除外＋下限"),
     ("MMB", "MLB", [], "QFN", "PRESERVE", "新コード・切替OFF＝M24l主候補の保持"),
     ("MMZ", "MLR", [], "QFN", "REGRESSION", "新コード・既定OFF回帰")]
rows, jobs = [], []
for pre, b, extra, pols, prof, label in V:
    for k in pols:
        t, bt = pre + k, b + k
        p, env = base[bt]
        ref = bt if prof == "PRESERVE" else ("H24R" + k if prof == "REGRESSION" else "")
        rows.append(dict(case=t, policy=PK[k], profile=prof, label=f"{PK[k]} {label}", base_run=bt, switches=" ".join(extra), reference=ref))
        jobs.append(" ".join([t, p] + env + extra))
w = csv.DictWriter(open("Config/Cases.csv", "w", newline="", encoding="utf-8"), list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
open("Logs/jobs.txt", "w").write("\n".join(jobs) + "\n")
print(len(rows))
