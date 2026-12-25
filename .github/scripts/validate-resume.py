#!/usr/bin/env python3
"""Reject resumed artifacts whose producing run or build sources are incompatible."""
import json
import os
import re
import subprocess
import sys

WORKFLOW = '.github/workflows/build-binary.yml'
def validate_run(run, repo, sha):
    if (run.get('event') not in ('push', 'workflow_dispatch') or
        run.get('path') != WORKFLOW or
        run.get('repository', {}).get('full_name') != repo or
        run.get('head_repository', {}).get('full_name') != repo or
        not re.fullmatch(r'[0-9a-f]{40}', sha) or
        run.get('head_sha') != sha):
        raise ValueError('Untrusted artifact run')

def main():
    run_id = sys.argv[1]
    if not re.fullmatch(r'[0-9]+', run_id):
        raise ValueError('Invalid run ID')
    repo = os.environ['GITHUB_REPOSITORY']
    run = json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/actions/runs/{run_id}'], text=True))
    source = os.environ['GITHUB_SHA']
    validate_run(run, repo, source)
    print('Artifact source verified:', source)

if __name__ == '__main__':
    main()
