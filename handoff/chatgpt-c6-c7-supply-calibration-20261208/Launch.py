"""Run the fixed resume controller with supply sensitivity staging."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
RESUME="b7f97a5e8ab3219d789de494c0240a45aca68239"
CAPITAL="5fa8272deacc7adc14b9229e66a8e55cc3ec73d5"
URL="https://github.com/spe-flatvat/SPE.git"


def main():
    args=sys.argv[1:]
    repo=Path(args[args.index("--repo")+1]).resolve()
    if not (repo/".git").exists():
        repo.mkdir(parents=True,exist_ok=True)
        subprocess.run(["git","-C",str(repo),"init","-q"],check=True)
    def blob(pin,path):
        return subprocess.check_output(["git","-C",str(repo),"cat-file","blob",pin+":"+path])
    for pin in (RESUME,CAPITAL):
        if subprocess.run(["git","-C",str(repo),"cat-file","-e",pin+"^{commit}"],stderr=subprocess.DEVNULL).returncode:
            subprocess.run(["git","-C",str(repo),"fetch","--no-tags",URL,"refs/heads/work/chatgpt-handoff",
                "refs/heads/work/claude-handoff","refs/tags/m20-baseline-20261130-source",
                "refs/tags/m20-baseline-20261130-claude-deps"],check=True)
            break
    cf="handoff/chatgpt-capital-recovery-addon-20261207/"
    source=blob(RESUME,"handoff/chatgpt-compound-risk-colab-resume-20261206/Resume.py").decode()
    capital_data={name:blob(CAPITAL,cf+name) for name in ("Capital.py","Parameters.json")}

    def hook(code,a,b):
        if code.count(a)!=1:
            raise ValueError("Unexpected pinned resume anchor: "+a)
        return code.replace(a,b)

    source=hook(source,'    sys.path.insert(0,str(fixed))\n    import Run',
        '''    for name,payload in capital_data.items():
        (fixed/name).write_bytes(payload)
    for name in ("Supply.py","Scenarios.json","Report.py"):
        copyfile(HERE/name,fixed/name)
    sys.path.insert(0,str(fixed))
    from Supply import stage
    stage(fixed)
    import Run''')
    source=hook(source,'HERE/"Resume.py",*(fixed.iterdir())','HERE/"Launch.py",HERE/"Config.json",*(fixed.iterdir())')
    source=hook(source,'signature=dict(pin=PIN,','signature=dict(controller=RESUME,capital=CAPITAL,pin=PIN,')
    source=hook(source,'if case not in ("CURRENT","NONE","BACKGROUND"):','if run.risk_kind(case)=="COMPOUND":')
    source=hook(source,'        if args.scope=="representative":\n            src=C4.hook',
                '        if False:\n            src=C4.hook')
    namespace=dict(__name__="supply_resume",__file__=__file__,capital_data=capital_data,RESUME=RESUME,CAPITAL=CAPITAL)
    exec(compile(source,"pinned resume with supply staging","exec"),namespace)
    return namespace["main"]()


if __name__=="__main__":
    sys.exit(main())
