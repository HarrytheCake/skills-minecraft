"""Prepare two empty Lite comparison workspaces. Never launch an agent or a game."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def prepare(out):
    out = out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError('choose a new directory outside the repository')
    protocol = (ROOT / 'docs/ZERO-SHOT.md').read_text(encoding='utf-8')
    section = protocol.split('## Lite prompt\n', 1)[1].split('\n## ', 1)[0]
    prompt, = [line[2:] for line in section.splitlines() if line.startswith('> ')]
    if not prompt.strip():
        raise ValueError('missing Lite prompt')
    out.mkdir(parents=True, exist_ok=False)
    for arm in ('baseline', 'lite'):
        (out / arm / 'project').mkdir(parents=True)
        (out / arm / 'profile').mkdir()
    subprocess.run([sys.executable, '-I', str(ROOT / 'scripts/export_profile.py'),
                    'lite', '--out', str(out / 'lite/profile')], check=True)
    # Evaluator-only inputs stay outside both projects and agent profiles.
    evaluator = out / 'evaluator'
    evaluator.mkdir()
    (evaluator / 'prompt.txt').write_bytes(prompt.encode('utf-8'))
    (evaluator / 'conditions.json').write_bytes(
        Path(__file__).with_name('conditions.example.json').read_bytes())
    manifest = {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(out.rglob('*')) if p.is_file()}
    (evaluator / 'inputs.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print('Prepared only. Set and freeze conditions before running either arm.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    prepare(parser.parse_args().out)
