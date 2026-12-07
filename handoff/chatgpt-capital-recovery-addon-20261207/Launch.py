"""Load the fixed SPE resume controller and apply isolated staging hooks."""
import json
from pathlib import Path
import subprocess
import sys

from Capital import replace_once, stage_sources

HERE=Path(__file__).resolve().parent
RESUME="b7f97a5e8ab3219d789de494c0240a45aca68239"
PATH="handoff/chatgpt-compound-risk-colab-resume-20261206/Resume.py"
URL="https://github.com/spe-flatvat/SPE.git"


def main():
    args=sys.argv[1:]
    repo=Path(args[args.index("--repo")+1]).resolve()
    if not (repo/".git").exists():
        repo.mkdir(parents=True,exist_ok=True)
        subprocess.run(["git","-C",str(repo),"init","-q"],check=True)
    def show():
        return subprocess.run(["git","-C",str(repo),"cat-file","blob",RESUME+":"+PATH],capture_output=True)
    source=show()
    if source.returncode:
        subprocess.run(["git","-C",str(repo),"fetch","--no-tags",URL,"refs/heads/work/chatgpt-handoff",
            "refs/heads/work/claude-handoff","refs/tags/m20-baseline-20261130-source",
            "refs/tags/m20-baseline-20261130-claude-deps"],check=True)
        source=show()
    source.check_returncode()
    code=replace_once(source.stdout.decode(),
        '    sys.path.insert(0,str(fixed))\n    import Run',
        '''    for name in ("Capital.py","Parameters.json"):
        copyfile(HERE/name,fixed/name)
    stage_sources(fixed,read(fixed/"Parameters.json"))
    sys.path.insert(0,str(fixed))
    import Run''')
    code=replace_once(code,'HERE/"Resume.py",*(fixed.iterdir())','HERE/"Launch.py",HERE/"Config.json",*(fixed.iterdir())')
    code=replace_once(code,'signature=dict(pin=PIN,','signature=dict(controller=RESUME,pin=PIN,')
    code=replace_once(code,'        new_output=local/"export"',
                      '''        from Compare import finish as capital_finish
        allow.update(capital_finish(args.repo,root,args.scope))
        new_output=local/"export"''')
    namespace=dict(__name__="capital_resume",__file__=__file__,stage_sources=stage_sources,RESUME=RESUME)
    exec(compile(code,"fixed controller with capital staging","exec"),namespace)
    return namespace["main"]()


if __name__=="__main__":
    sys.exit(main())
