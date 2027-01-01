"""Execute the fixed standard-SQ launcher in the worker's virtual filesystem (public release)."""
import contextlib
import csv
import concurrent.futures
import importlib
import io
import json
import math
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import time

ROOT = Path('/spe')
BASE_MODULES = set(sys.modules)
PROGRESS = sys.stdout
child_timings = []
PROCESS_APIS = {name: getattr(subprocess, name) for name in ('run', 'call', 'check_output')}


def run_child(command, *, check=False, cwd=None, env=None, stdout=None,
              stderr=None, capture_output=False, text=False, **options):
    if options or stderr not in (None, subprocess.STDOUT):
        raise ValueError(f'Unsupported process options: {options}, stderr={stderr}')
    if command == 'lscpu':
        raise FileNotFoundError('lscpu is unavailable on wasm32')
    if isinstance(command, str):
        raise ValueError(f'Unsupported shell command: {command}')
    command = list(map(str, command))
    if command[0] in ('git','curl'):
        data = git(command)
        return subprocess.CompletedProcess(command, 0, data.decode() if text else data,
                                           '' if text else b'')
    if capture_output or text:
        raise ValueError('Unexpected captured Python subprocess')
    if Path(command[0]).name not in ('python', 'python3', 'python3.12'):
        if command[0] != sys.executable:
            raise ValueError(f'Unsupported child: {command[:3]}')
    args = command[1:]
    if args[0] == '-B':
        args = args[1:]
    script = Path(args[0]).resolve()
    if not script.is_file() or not any(script.is_relative_to(root) for root in (ROOT, Path('/tmp'))):
        raise ValueError(f'Unexpected Python worker: {script}')
    started = time.perf_counter()
    print(f'実行中 {script.name} {args[1] if len(args) > 1 else ""}', flush=True, file=PROGRESS)
    old_dir, old_args, old_path = Path.cwd(), sys.argv, sys.path[:]
    old_env = dict(os.environ)
    modules = {}
    for name, module in list(sys.modules.items()):
        if name in BASE_MODULES:
            continue
        file = getattr(module, '__file__', None)
        if file and any(Path(file).is_relative_to(root) for root in (ROOT, Path('/tmp'))):
            modules[name] = sys.modules.pop(name)
    status = 0
    try:
        if cwd is not None:
            os.chdir(cwd)
        if env is not None:
            os.environ.clear()
            os.environ.update(env)
        sys.argv = args
        sys.path[:] = [str(script.parent), *os.environ.get('PYTHONPATH', '').split(os.pathsep), *INITIAL_PATH]
        with contextlib.ExitStack() as stack:
            if stdout is not None:
                stream = stdout
                if 'b' in getattr(stdout, 'mode', ''):
                    stream = io.TextIOWrapper(stdout, encoding='utf-8', write_through=True)
                    stack.callback(stream.detach)
                stack.enter_context(contextlib.redirect_stdout(stream))
                if stderr == subprocess.STDOUT:
                    stack.enter_context(contextlib.redirect_stderr(stream))
            try:
                runpy.run_path(str(script), run_name='__main__')
            except SystemExit as error:
                status = error.code or 0
    finally:
        for name, module in list(sys.modules.items()):
            file = getattr(module, '__file__', None)
            if name not in BASE_MODULES and file and any(
                Path(file).is_relative_to(root) for root in (ROOT, Path('/tmp'))
            ):
                sys.modules.pop(name, None)
        sys.modules.update(modules)
        sys.argv, sys.path[:] = old_args, old_path
        os.chdir(old_dir)
        os.environ.clear()
        os.environ.update(old_env)
        importlib.invalidate_caches()
        child_timings.append(dict(script=script.name, argument=args[1] if len(args)>1 else "",
                                  seconds=time.perf_counter()-started))
    result = subprocess.CompletedProcess(command, status)
    if check:
        result.check_returncode()
    return result


def git(command):
    blobs = ROOT / 'git-blobs'
    if command[0] == 'curl':
        prefix = 'https://raw.githubusercontent.com/spe-flatvat/SPE/'
        if not command[-1].startswith(prefix):
            raise ValueError(f'Unsupported curl invocation {command}')
        return (blobs / command[-1].removeprefix(prefix)).read_bytes()
    args = command[3:] if command[1] == '-C' else command[1:]
    if args[:2] == ['cat-file', '-e']:
        if not (blobs / args[2]).is_dir():
            raise ValueError(f'Missing fixed source commit: {args[2]}')
        return b''
    if args[:2] == ['cat-file', 'blob'] or args[0] == 'show':
        pin, source = args[-1].split(':', 1)
        return (blobs / pin / source).read_bytes()
    if args[:3] == ['worktree', 'add', '--detach']:
        destination, pin = Path(args[3]), args[4]
        source = blobs / pin
        if not source.is_dir():
            raise ValueError(f'Missing fixed worktree: {pin}')
        shutil.copytree(source, destination, dirs_exist_ok=True)
        return b''
    if args[:3] == ['worktree', 'remove', '--force']:
        shutil.rmtree(args[3])
        return b''
    raise ValueError(f'Unsupported Git invocation {command}')


class SequentialExecutor:
    def __init__(self, max_workers=None):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        return False

    def map(self, callback, *iterables):
        return map(callback, *iterables)


def run():
    global INITIAL_PATH
    INITIAL_PATH = sys.path[:]
    spec = json.loads((ROOT / 'launch.json').read_text())
    os.chdir(spec['cwd'])
    sys.dont_write_bytecode = True
    from importlib.util import module_from_spec, spec_from_file_location
    stagehook = spec_from_file_location('m24_stagehook', ROOT/'stages/bank_cb/StageHook.py')
    module = module_from_spec(stagehook)
    stagehook.loader.exec_module(module)
    _, _, _, _, engine, staging, *_ = spec['argv']
    Path(staging).parent.mkdir(parents=True, exist_ok=True)
    stage_started = time.perf_counter()
    module.prepare(Path(engine), Path(staging))
    stage_seconds = time.perf_counter() - stage_started
    subprocess.run = run_child
    subprocess.call = lambda command, **kw: run_child(command, **kw).returncode
    subprocess.check_output = lambda command, **kw: run_child(command, check=True, **kw).stdout
    executor = concurrent.futures.ThreadPoolExecutor
    concurrent.futures.ThreadPoolExecutor = SequentialExecutor
    started = time.perf_counter()
    failure = None
    code = 1
    try:
        code = run_child(spec['argv'], env=dict(os.environ, **spec['env'])).returncode
    except Exception as error:
        failure = f'{type(error).__name__}: {error}'
    finally:
        concurrent.futures.ThreadPoolExecutor = executor
        for name, function in PROCESS_APIS.items():
            setattr(subprocess, name, function)
    outputs = Path(spec['argv'][-1])
    files = [str(p.relative_to(ROOT)) for p in sorted(outputs.glob('*.csv'))]
    annual = outputs / 'Kernel_ON_Annual.csv'
    volume = outputs / 'Volume_Measure_Annual.csv'
    def read_csv(path):
        if not path.is_file():
            return []
        with path.open(newline='') as stream:
            return list(csv.DictReader(stream))
    volume_rows = read_csv(volume)
    volumes = {row['year']: row for row in volume_rows}
    rows = []
    for row in read_csv(annual):
        year = int(row['year'])
        prices = row if year == 2026 else volumes.get(str(year), {})
        real_column = 'real_gdp' if year == 2026 else 'real_gdp_constant_price'
        rows.append(dict(year=year, nominal=prices.get('gdp_nominal'),
                         real=prices.get(real_column), disposable=float(row["HH_disposable"])/float(row["defl"]),
                         debt=row.get('gg_debt')))
    annual_complete = [row['year'] for row in rows] == list(range(2026, 2056))
    volume_complete = [row['year'] for row in volume_rows] == [str(year) for year in range(2027, 2056)]
    values_complete = all(row[k] not in (None, '') and math.isfinite(float(row[k]))
                          for row in rows for k in ('real', 'nominal'))
    if code == 0 and not (annual_complete and volume_complete and values_complete) and not failure:
        failure = '正式年次表または価格・数量の出力が不足しています'
    logs = [path.read_text(errors='replace')
            for path in sorted(outputs.glob('job/staged/*/Execution.log'))]
    stop = next((line[:500] for log in logs for line in log.splitlines() if 'STOP' in line), None)
    execution = '\n'.join(log[-16384:] for log in logs)
    complete = code == 0 and not stop and not failure and annual_complete and volume_complete and values_complete
    return dict(returncode=code, files=files, seconds=time.perf_counter()-started,
                complete=complete, rows=rows, stage_seconds=stage_seconds, child_timings=child_timings, stop=stop, error=failure, execution=execution)
