"""Summarize observed browser timings and retain nested Python phase measurements."""
import argparse
import csv
import json
from pathlib import Path
import re


def summarize(path):
    data = json.loads(path.read_text())
    result = data['result']
    phases = data['phases']
    timing = {phase: float(phases[field]) / 1000 for phase, field in [
        ('bootstrap_s', 'bootstrap_ms'), ('packages_s', 'packages_ms'),
        ('input_registration_s', 'model_upload_ms'), ('python_s', 'computation_ms'),
    ]}
    run = re.search(r'Committed (\d+) years; trial rows (\d+) elapsed=([\d.]+)s', result.get('execution', ''))
    resources = data.get('resources', [])
    download = sum(r['encoded_bytes'] for r in resources if r['transfer_bytes'] > 0)
    transfer = sum(r['transfer_bytes'] for r in resources)
    children = {r['argument']: r['seconds'] for r in result.get('child_timings', [])}
    return {'browser': data['browser'], 'case': data['caseId'],
            'wall_s': data['page_ms'] / 1000, **timing,
            'stage_s': result['stage_seconds'],
            'anchor_s': children.get('--anchor'), 'finance_worker_s': children.get('--f-worker'),
            'engine_committed_loop_s': run.group(3) if run else None,
            'engine_trial_rows': run.group(2) if run else None,
            'output_read_s': phases.get('output_read_ms', 0) / 1000 if 'output_read_ms' in phases else None,
            'post_to_page_s': (data['page_ms'] - data['worker_total_ms']) / 1000,
            'encoded_body_bytes_for_entries_with_transfer': download, 'worker_network_transfer_bytes': transfer,
            'resource_entries': len(resources), 'wasm_bytes': data['memory'].get('after_computation'),
            'complete': result['complete']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('runs', nargs='+', type=Path)
    args = parser.parse_args()
    results = [{'run': str(path.parent), **summarize(path)} for path in args.runs]
    with args.output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
