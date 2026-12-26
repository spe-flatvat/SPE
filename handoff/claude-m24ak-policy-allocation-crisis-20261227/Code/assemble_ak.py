"""Collect the M24ak delivery into the new folder of the local repository (run after all runs; analysis output is copied in afterwards)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/home/claude/m24ak')
G = Path('/home/claude/spe')
P = G / 'handoff/claude-m24ak-policy-allocation-crisis-20261227'
AJ = G / 'handoff/claude-m24aj-crisis-finance-recovery-20261227'
STAGE = Path('/home/claude/m22w/run-x/stages/bank_cb')
RUNS = Path('/dev/shm/m24ak')


def mk(d):
    (P / d).mkdir(parents=True, exist_ok=True)
    return P / d


def put(src, dst):
    assert not dst.exists(), ('never overwrite', dst)
    shutil.copy(src, dst)


# the code used by the runs must still be the code being delivered
for line in (W / 'pre/stage_md5_at_run.txt').read_text().splitlines():
    h, path = line.split(maxsplit=1)
    assert hashlib.md5(Path(path).read_bytes()).hexdigest() == h, ('stage changed after the runs', path)
shutil.copytree(STAGE, P / 'Runtime/bank_cb', ignore=shutil.ignore_patterns('__pycache__'))
code = mk('Code')
for n in ('analyze_ak.py', 'build_ui_ak.py', 'ui_check_ak.js', 'assemble_ak.py', 'docs_ak.py'):
    put(W / 'code' / n, code / n)
put(W / 'seqak.sh', code / 'seqak.sh')
d = subprocess.run(['diff', '-ruN', '-x', '__pycache__', str(AJ / 'Runtime/bank_cb'), str(P / 'Runtime/bank_cb')],
                   capture_output=True, text=True)
assert d.returncode == 1
(code / 'Diff.patch').write_text(d.stdout.replace(str(AJ) + '/', 'm24aj/').replace(str(P) + '/', 'm24ak/'))
put(AJ / 'Repro_Code/repro.sh', mk('Repro_Code') / 'repro.sh')

cfg = mk('Config')
for n in ('Common_Base_Input_IO2020_M24e.csv', 'Export_Path_M24j_SQ.csv'):
    put(AJ / 'Config' / n, cfg / n)
jobs = (W / 'jobs/all.txt').read_text().replace(str(G / 'handoff/claude-m24ah-cumulative-integration-20261226/Config'), '{INPUT}')
assert '/home/' not in jobs and '/dev/' not in jobs, 'absolute path left'
(cfg / 'Jobs.txt').write_text(jobs)
put(W / 'out/Profiles.md', cfg / 'Profiles.md')
tags = [l.split()[0] for l in jobs.splitlines() if l.strip()]

logs = mk('Logs')
put(W / 'out/Expectations.md', logs / 'Expectations.md')
put(W / 'out/Failure_Log.md', logs / 'Failure_Log.md')
put(W / 'out/MT_first_run_Execution.log', logs / 'MT_first_run_Execution.log')
for n in ('Rerun_Comparison.csv', 'Rerun_Comparison_second_to_delivered.csv'):
    put(W / 'out' / n, logs / n)
raw = mk('Raw/Risk_Events')
for t in tags:
    f = RUNS / f'X_{t}/Risk_Events.csv'
    if f.exists() and t.split('_')[1] in ('M', 'AC', 'ACS', 'CS', 'FZ', 'FZE', 'PS031'):
        put(f, raw / f'{t}.csv')
times = {}
for l in open('/home/claude/m22w/times.txt'):
    a = l.split()
    if a and a[0] in tags:
        times[a[0]] = l.strip()      # the last line per tag is the delivered run
mk('Results')
(P / 'Results/Run_Times.txt').write_text(''.join(times[t] + '\n' for t in tags if t in times))

led = mk('Ledger')
put(W / 'out/Environment.md', led / 'Environment.md')
rows = []
for f in sorted((P / 'Runtime').rglob('*')):
    if f.is_file():
        rows.append(('runtime_stage', str(f.relative_to(P)), f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()))
for f in sorted(cfg.glob('*.csv')):
    rows.append(('fixed_input', str(f.relative_to(P)), f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()))
for commit, path, role in (
        ('2aa1e96575d3ddc7dc542f056c4dfae9fd1df028', 'handoff/claude-m24aj-crisis-finance-recovery-20261227/Report.md', 'basis_m24aj'),
        ('2aa1e96575d3ddc7dc542f056c4dfae9fd1df028', 'handoff/claude-m24aj-crisis-finance-recovery-20261227/Results/Raw_Run_Hashes.csv', 'basis_m24aj'),
        ('2aa1e96575d3ddc7dc542f056c4dfae9fd1df028', 'handoff/claude-m24aj-crisis-finance-recovery-20261227/UI/Comparison_M24aj_Standalone.html', 'basis_m24aj'),
        ('5b276b45e045644b1f5500a092fea1f5fce136d3', 'handoff/claude-m24ak-policy-allocation-crisis-request-20261227/Request.md', 'request'),
        ('9cb76462e1a0c5d737cddab5e98e6de5b86b0702', 'policies/FreedomPolicies.md', 'formal_policy'),
        ('9cb76462e1a0c5d737cddab5e98e6de5b86b0702', 'policies/New3linesPolicies.md', 'formal_policy'),
        ('9cb76462e1a0c5d737cddab5e98e6de5b86b0702', 'docs/CommonRiskEvents.md', 'risk_definition')):
    b = subprocess.run(['/usr/bin/git', '-C', str(G), 'show', f'{commit}:{path}'], capture_output=True, check=True).stdout
    rows.append((role, f'{commit}:{path}', len(b), hashlib.sha256(b).hexdigest()))
with open(led / 'Fixed_Dependencies.csv', 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['role', 'path', 'bytes', 'sha256'])
    w.writerows(rows)
print(len(tags), 'jobs;', len(times), 'timed;', len(list(raw.glob('*.csv'))), 'ledgers;', len(rows), 'dependencies')
