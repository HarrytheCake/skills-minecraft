"""Track local evidence for one Minecraft release. Never run project code, publish or grant approval."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

STATE = '.mc-workflow.json'
EXTRAS = ('guide', 'video', 'narration', 'thumbnail', 'post')
BLOCKERS = ('setup', 'budget', 'decision', 'permission', 'test', 'tool')


def plan(profile, include):
    if profile not in ('lite', 'full') or not isinstance(include, list) or not set(include) <= set(EXTRAS):
        raise ValueError('invalid workflow selection')
    if profile == 'lite' and include:
        raise ValueError('creator outputs require Full')
    deps = {'brief': [], 'environment': ['brief'], 'build': ['environment'], 'gameplay': ['build'],
            'docs': ['gameplay'], 'release-preview': ['docs']}
    media = []
    if 'guide' in include:
        deps['guide'] = ['gameplay']
        media.append('guide')
    if 'video' in include or 'narration' in include:
        deps['capture'] = ['gameplay']
        deps['edit'] = ['capture']
        if 'narration' in include:
            deps['narration'] = ['edit']
            media.append('narration')
        else:
            media.append('edit')
    if 'thumbnail' in include:
        deps['thumbnail'] = ['gameplay']
        media.append('thumbnail')
    if media:
        deps['media-review'] = media
    if 'post' in include:
        deps['post-preview'] = ['release-preview'] + (['media-review'] if media else [])
    return deps


def local(root, name):
    if not isinstance(name, str) or not name or ':' in name or '\\' in name:
        raise ValueError('use workspace-relative paths with forward slashes')
    parts = name.split('/')
    if any(p.lower() in ('', '.', '..', '.git', STATE) or p.lower().startswith('.env') for p in parts):
        raise ValueError('choose specific local artifacts, not the workspace, secrets or workflow state')
    path = root.joinpath(*parts)
    if path.resolve() != path or not path.is_relative_to(root):
        raise ValueError('redirected artifact')
    return path


def fingerprint(root, name, directory=False):
    path = local(root, name)
    if directory and path.is_dir():
        entries = [(p.name, fingerprint(root, p.relative_to(root).as_posix(), True))
                   for p in sorted(path.iterdir(), key=lambda p: p.name)]
        return hashlib.sha256(json.dumps(entries).encode()).hexdigest()
    if not path.is_file() or (not directory and not path.stat().st_size):
        raise ValueError('missing or empty evidence, or missing input: ' + name)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(root, inputs, evidence):
    if not inputs and not evidence:
        raise ValueError('missing checkpoint files')
    if not evidence or set(inputs) & set(evidence):
        raise ValueError('use separate input and evidence paths')
    return {'inputs': {p: fingerprint(root, p, True) for p in inputs},
            'evidence': {p: fingerprint(root, p) for p in evidence}}


def status(root, state):
    deps = plan(state['profile'], state['include'])
    stages, ready = {}, []
    for stage, parents in deps.items():
        saved = state['records'].get(stage)
        if any(stages[p] != 'recorded' for p in parents):
            stages[stage] = 'stale' if saved else 'waiting'
            continue
        if not saved:
            stages[stage] = 'ready'
        elif 'blocked' in saved:
            stages[stage] = 'blocked:' + saved['blocked']
        else:
            try:
                current = snapshot(root, saved['inputs'], saved['evidence'])
                stages[stage] = 'recorded' if current == saved else 'stale'
            except (OSError, ValueError):
                stages[stage] = 'stale'
        if stages[stage] in ('ready', 'stale'):
            ready.append(stage)
    costs = state['attempts']
    metrics = {'attempts': len(costs)}
    for field in ('tokens', 'seconds'):
        metrics[field] = sum(row[field] for row in costs) if costs and all(row[field] is not None for row in costs) else None
    return dict(profile=state['profile'], stages=stages, ready=ready, metrics=metrics,
                preparation_recorded=all(s == 'recorded' for s in stages.values()))


def record(root, state, stage, inputs, evidence, blocked, tokens, seconds):
    deps = plan(state['profile'], state['include'])
    if stage not in deps:
        raise ValueError('stage not in this workflow')
    before = status(root, state)['stages']
    if any(before[p] != 'recorded' for p in deps[stage]):
        raise ValueError('record current prerequisite evidence first')
    if any(n is not None and n < 0 for n in (tokens, seconds)):
        raise ValueError('costs must be nonnegative')
    if blocked:
        if inputs or evidence or blocked not in BLOCKERS:
            raise ValueError('a blocked attempt cannot certify files')
        entry = {'blocked': blocked}
    else:
        if stage == 'build' and not inputs:
            raise ValueError('track build sources and configuration with --input')
        entry = snapshot(root, inputs, evidence)
    records = state['records']
    if records.get(stage) != entry:
        changed = {stage}
        for child, parents in deps.items():
            if changed.intersection(parents):
                records.pop(child, None)
                changed.add(child)
    records[stage] = entry
    state['attempts'].append(dict(stage=stage, blocked=blocked, tokens=tokens, seconds=seconds))


def save(path, state, original):
    data = (json.dumps(state, indent=2, sort_keys=True) + '\n').encode()
    if original is None:
        with path.open('xb') as stream:
            stream.write(data)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_bytes(data)
        if path.is_symlink() or path.read_bytes() != original:
            raise ValueError('workflow changed during update; reload status')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    commands = parser.add_subparsers(dest='action', required=True)
    init = commands.add_parser('init')
    init.add_argument('--profile', choices=('lite', 'full'), required=True)
    init.add_argument('--include', choices=EXTRAS, nargs='+', default=[])
    commands.add_parser('status')
    mark = commands.add_parser('record')
    mark.add_argument('stage')
    mark.add_argument('--input', nargs='+', default=[])
    mark.add_argument('--evidence', nargs='+', default=[])
    mark.add_argument('--blocked', choices=BLOCKERS)
    mark.add_argument('--tokens', type=int)
    mark.add_argument('--seconds', type=int)
    args = parser.parse_args()
    try:
        root = args.workspace.resolve(strict=True)
        path = root / STATE
        if not root.is_dir() or path.is_symlink():
            raise ValueError('expected an existing workspace and a regular checkpoint file')
        original = None
        if args.action == 'init':
            state = dict(version=1, profile=args.profile, include=args.include, records={}, attempts=[])
        else:
            original = path.read_bytes()
            state = json.loads(original)
            if state['version'] != 1:
                raise ValueError('unsupported workflow version')
            if args.action == 'record':
                record(root, state, args.stage, args.input, args.evidence, args.blocked, args.tokens, args.seconds)
        result = status(root, state)
        if args.action != 'status':
            save(path, state, original)
        print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
