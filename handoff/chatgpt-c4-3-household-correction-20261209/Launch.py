"""Reuse the fixed supply controller with C4.2-only staging."""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PIN="43113c6b486ab41c5e945948de29f9927ea12022"
FOLDER="handoff/chatgpt-c6-c7-supply-calibration-20261208/"
GRID="handoff/chatgpt-n3-aligned-labor-baseline-20261123/BASE_SQ_UNCHANGED/Component_Initialization.json"
SOURCE="6ffd83bb2ce4944ea59690b63e93aca1f6826c40"

def main():
    repo=Path(sys.argv[sys.argv.index("--repo")+1]).resolve()
    if not (repo/".git").exists():
        repo.mkdir(parents=True,exist_ok=True)
        subprocess.run(["git","-C",str(repo),"init","-q"],check=True)
    def blob(pin,p):
        return subprocess.check_output(["git","-C",str(repo),"cat-file","blob",pin+":"+p])
    if subprocess.run(["git","-C",str(repo),"cat-file","-e",PIN+"^{commit}"],stderr=subprocess.DEVNULL).returncode:
        subprocess.run(["git","-C",str(repo),"fetch","--no-tags","https://github.com/spe-flatvat/SPE.git",
            "refs/heads/work/chatgpt-handoff","refs/heads/work/claude-handoff",
            "refs/tags/m20-baseline-20261130-source","refs/tags/m20-baseline-20261130-claude-deps"],check=True)
    grid=json.loads(blob(SOURCE,GRID))["household"]
    source=blob(PIN,FOLDER+"Launch.py").decode()
    def replace(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise ValueError("Pinned launcher anchor "+a)
        source=source.replace(a,b)
    replace('    for name in ("Supply.py","Scenarios.json","Report.py"):',r'''    (fixed/"Supply.py").write_bytes(supply_sources["Supply.py"])
    (fixed/"Scenarios.json").write_bytes(supply_sources["Scenarios.json"])
    (fixed/"BaseReport.py").write_bytes(supply_sources["Report.py"])
    (fixed/"Grid.json").write_bytes(grid)
    for name in ("Household.py","Plan.py","Stage.py","Settings.json","Report.py"):''')
    replace('    from Supply import stage','    from Stage import stage')
    replace('    namespace=dict(__name__="supply_resume",__file__=__file__,capital_data=capital_data,RESUME=RESUME,CAPITAL=CAPITAL)',
        r'''    source=hook(source,'jobs={case:([representative] if case in rules["sensitivity"]',
        'from Plan import job\n    jobs={case:([job(case)] if case in rules["sensitivity"]')
    source=hook(source,'        new_output=local/"export"',
        '        allow.update(p.name for p in (root/"deliver").glob("Cells_*.csv"))\n        new_output=local/"export"')
    source=hook(source,'        if files!=allow:',
        '        if files!=allow|{p.name for p in (root/"deliver").glob("Cells_*.csv")}:')
    source=hook(source,'        new_output.rename(args.output)',
        '        copyfile(root/"deliver"/"Cash_Sources.csv",new_output/"Cash_Sources.csv")\n        new_output.rename(args.output)')
    source=hook(source,'        if files!=allow|', '        files.discard("Cash_Sources.csv")\n        if files!=allow|')
    namespace=dict(__name__="household_resume",__file__=__file__,capital_data=capital_data,
                   RESUME=RESUME,CAPITAL=CAPITAL,supply_sources=supply_sources,grid=grid)''')
    files={n:blob(PIN,FOLDER+n) for n in ("Supply.py","Scenarios.json","Report.py")}
    g=dict(__name__="household_launch",__file__=__file__,supply_sources=files,grid=json.dumps(grid).encode())
    exec(compile(source,"pinned supply launcher with household staging","exec"),g)
    return g["main"]()

if __name__=="__main__":
    sys.exit(main())
