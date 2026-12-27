import json
import os
from pathlib import Path
import sys
def capture(event, args):
    if event != 'subprocess.Popen':
        return
    _, argv, _, env = args
    if not isinstance(argv, (list, tuple)) or not any(str(a).endswith('/RunSelected.py') for a in argv):
        return
    root = os.environ['SPE_PROBE_ROOT']
    config = os.environ['SPE_PROBE_CONFIG']
    probe = Path(argv[-1]).name
    case = probe.removeprefix('X_PROBE_')
    def relocate(value):
        return value.replace(config, '/spe/config').replace(root, '/spe').replace(probe,'X_'+case)
    env = {k:relocate(v) for k,v in env.items() if (
        k.startswith(('SPE_', 'SELECT_', 'SHIM_')) or k == 'PYTHONPATH'
    ) and not k.startswith('SPE_PROBE_') and k != 'SPE_GIT_URL'}
    spec = {'cwd':relocate(os.getcwd()),'argv':[relocate(str(a)) for a in argv], 'env':env}
    output = Path(os.environ['SPE_PROBE_OUT']) / (case+'.json')
    output.write_text(json.dumps(spec,indent=2,sort_keys=True)+'\n')
    os._exit(0)
sys.addaudithook(capture)
