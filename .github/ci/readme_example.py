"""Run the first `trim` command in the README, exactly as a reader would copy it.

Then run it for two theorems whose removals move or drop a hidden helper.
"""
from pathlib import Path
import re
import shlex
import subprocess
import sys


def trim(command):
    out = Path(command[command.index('--out') + 1])
    run = subprocess.run([sys.executable, '-m', 'stage1.cli', *command[1:]], capture_output=True, text=True)
    print(run.stdout + run.stderr)
    if run.returncode or 'kernel tier passed' not in run.stdout:
        sys.exit('The README example failed')
    subprocess.run(['lake', 'build'], cwd=out, check=True)
    kept = [p for p in out.rglob('*.lean') if '.lake' not in p.parts]
    print(f'{len(kept)} Lean files in the result')
    if len(kept) > 10:
        sys.exit('The README example removed much less than it should')


text = Path('README.md').read_text().replace('\\\n', ' ')
command = shlex.split(re.search(r'^proof-reducer trim https://.+$', text, re.M)[0])
trim(command)
target, out = command.index('--target') + 1, command.index('--out') + 1
for number, name in enumerate(('List.headD_eq_head?', 'Batteries.UnionFind.equiv_union'), 2):
    trim([name if i == target else f'{part}-{number}' if i == out else part for i, part in enumerate(command)])
