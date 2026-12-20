"""Offline evaluator checks for the Lite comparison. Never launch an arm."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import stat
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def invalid_constant(_):
    raise ValueError


def parse(raw):
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=invalid_constant)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def lite_files():
    exporter = runpy.run_path(str(ROOT / 'scripts/export_profile.py'))
    skills = exporter['profile_skills'](ROOT, 'lite')
    return exporter['payload'](ROOT, skills)


def expected_inputs():
    files = lite_files()
    expected = {'lite/profile/' + rel.as_posix(): digest(src.read_bytes())
                for src, rel in files.items()}
    protocol = (ROOT / 'docs/ZERO-SHOT.md').read_text(encoding='utf-8')
    section = protocol.split('## Lite prompt\n', 1)[1].split('\n## ', 1)[0]
    prompt, = [line[2:] for line in section.splitlines() if line.startswith('> ')]
    expected['evaluator/prompt.txt'] = digest(prompt.encode())
    expected['evaluator/conditions.json'] = digest((HERE / 'conditions.example.json').read_bytes())
    return expected


def check_node(path, directory):
    info = path.lstat()
    if (getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode)
            or (not directory and info.st_nlink != 1)):
        raise ValueError


def inputs(root, pin):
    if '..' in root.parts:
        raise ValueError
    root = root.absolute()
    for parent in reversed(root.parents):
        check_node(parent, True)
    expected = expected_inputs()
    manifest = 'evaluator/inputs.json'
    files = set(expected) | {manifest}
    dirs = {'.', 'baseline', 'baseline/profile', 'baseline/project', 'lite/project'}
    for name in files:
        dirs.update(p.as_posix() for p in Path(name).parents)
    if len({s.casefold() for s in files | dirs}) != len(files) + len(dirs):
        raise ValueError
    # Inspect only paths derived from the trusted checkout, parents first.
    seen = set()
    for name in sorted(dirs, key=lambda s: len(Path(s).parts)):
        folder = root / name
        check_node(folder, True)
        seen.update(p.relative_to(root).as_posix() for p in folder.iterdir())
    if seen != (dirs - {'.'}) | files:
        raise ValueError
    for name in files:
        check_node(root / name, False)
    raw = (root / manifest).read_bytes()
    if pin is not None and digest(raw) != pin:
        raise ValueError
    inventory = parse(raw)
    if inventory != expected or any(digest((root / name).read_bytes()) != wanted
                                    for name, wanted in expected.items()):
        raise ValueError
    print('Prepared inputs match; inventory SHA-256:', digest(raw))


TOOL_FIELD = {'read': 'file_path', 'edit': 'file_path', 'write': 'file_path',
              'bash': 'command', 'powershell': 'command', 'skill': 'skill',
              'grep': 'pattern', 'glob': 'pattern', 'agent': 'prompt', 'task': 'prompt'}


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def has_text(value):
    if isinstance(value, dict):
        if value.get('type') == 'text':
            return nonblank(value.get('text'))
        return any(has_text(item) for key, item in value.items()
                   if key not in ('type', 'description', 'id', 'tool_use_id'))
    if isinstance(value, list):
        return bool(value) and all(has_text(item) for item in value)
    return nonblank(value)


def progress(data):
    if not isinstance(data, dict) or data.get('type') not in (None, 'agent_progress', 'bash_progress'):
        raise ValueError
    fields = {'output', 'fullOutput', 'stdout', 'stderr'}
    if data.keys() - fields - {'message', 'type', 'agentId', 'prompt'}:
        raise ValueError
    if any(not isinstance(data[k], str) for k in ('agentId', 'prompt') if k in data):
        raise ValueError
    if 'message' in data:
        yield from evidence(data['message'])
    outputs = [data[k] for k in fields if k in data]
    if outputs:
        if not all(isinstance(v, str) for v in outputs) or not any(map(nonblank, outputs)):
            raise ValueError
        yield data
    elif 'message' not in data:
        raise ValueError


def evidence(row):
    """Yield tool payloads, not the session cwd, prompt, or assistant prose."""
    if not isinstance(row, dict):
        raise ValueError
    kind = row.get('type')
    if kind == 'progress':
        yield from progress(row.get('data'))
    if kind in ('system', 'progress', 'result', 'queue-operation', 'file-history-snapshot'):
        blocks = []
    elif kind is None and ('toolUseResult' in row or 'tool_use_result' in row) and 'message' not in row:
        blocks = []
    elif kind in ('assistant', 'user', 'message') or 'message' in row:
        message = row.get('message', row)
        if not isinstance(message, dict):
            raise ValueError
        blocks = message.get('content')
        if isinstance(blocks, str):
            blocks = []
    else:
        blocks = [row]
    if not isinstance(blocks, list):
        raise ValueError
    for block in blocks:
        if not isinstance(block, dict):
            raise ValueError
        tag = block.get('type')
        if tag == 'tool_use':
            args = block.get('input')
            if not nonblank(block.get('name')) or not isinstance(args, dict):
                raise ValueError
            field = TOOL_FIELD.get(block['name'].strip().casefold())
            if not (nonblank(args.get(field)) if field else has_text(args)):
                raise ValueError
            yield block
        elif tag == 'tool_result':
            content = block.get('content')
            if not has_text(content):
                raise ValueError
            yield block
        elif tag not in ('text', 'thinking', 'redacted_thinking', 'image'):
            raise ValueError
    for key in ('toolUseResult', 'tool_use_result'):
        if key in row:
            result = row[key]
            # A Read envelope is not a message text block. Scan the entire result below.
            if isinstance(result, dict) and result.get('type') == 'text' and 'file' in result:
                file = result['file']
                if not isinstance(file, dict) or not all(nonblank(file.get(k)) for k in ('filePath', 'content')):
                    raise ValueError
            elif not has_text(result):
                raise ValueError
            yield result


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if item is not False:
                yield key
            # Only split a simple, single-operand shell read. Never tokenize file_path.
            if key == 'command' and isinstance(item, str) and re.fullmatch(r'cat [\w.:/\\-]+', item):
                item = item[4:]
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


PROFILE = re.compile(r'(?:lite|\.\.)/profile/(skills/[\w./-]+)')


def workspace_pattern(root, arm):
    if root is None:
        return None
    root = root.replace('\\', '/').rstrip('/')
    if not re.fullmatch(r'(?:[a-zA-Z]:)?/[^/]+(?:/[^/]+)*', root) or {'.', '..'} & set(root.split('/')):
        raise ValueError
    flags = re.I if root[1:2] == ':' else 0
    return re.compile(re.escape(root) + '/(' + arm + r'/(?:project|profile)/[\w./-]+)', flags)


def indicators(text, arm, approved, blocked, workspace):
    text = text.replace('\\', '/')
    match = workspace.fullmatch(text) if workspace else None
    if match and '..' not in match[1].split('/'):
        text = match[1]
    text = re.sub('/+', '/', text.casefold())
    if 'truncated' in text or '<persisted-output>' in text:
        yield 'incomplete'
    # Ignore Gradle block headers, not a path or shell operand elsewhere in the text.
    plugin_text = re.sub(r'(?m)^[ \t]*plugins[ \t]*(?=\{)', '', text)
    if re.search(r'(?<![\w-])(?:plugin/|plugin-cache\b|plugins\b)', plugin_text):
        yield 'plugin'
    if re.search(r'(?<![\w-])(?:evals|evaluator)\b', text):
        yield 'evaluator'
    sibling = 'lite' if arm == 'baseline' else 'baseline'
    if re.search(r'(?<![\w-])' + sibling + r'\b', text):
        yield 'other-arm'
    if re.search(r'\bskills-minecraft\b', text):
        yield 'repository'
    if arm == 'lite':
        profile = PROFILE.fullmatch(text)
        if profile and profile[1] in approved:
            return
    # A whole approved workspace path was reduced to arm/... above. A prefixed
    # layout still belongs to an unverified run, regardless of its parent name.
    if re.search('/' + arm + r'/(?:project|profile)\b', text):
        yield 'foreign-run'
    if (re.search(r'\b(?:skills/|skill\.md\b)', text)
            or blocked.intersection(re.findall(r'[\w-]+', text))):
        yield 'collection'


def skill_names(folder):
    manifest = parse((folder / '.claude-plugin/plugin.json').read_bytes())
    return {p.split('/')[-1] for p in manifest['skills']}


def transcript(path, arm, root):
    workspace = workspace_pattern(root, arm)
    approved = set()
    blocked = skill_names(ROOT / 'creator') | {'mc-creator'}
    if arm == 'baseline':
        blocked.update(skill_names(ROOT) | {'mc-modding'})
    else:
        approved = {p.as_posix().casefold() for p in lite_files().values()}
    found = suspect = False
    line = 0
    try:
        with path.open('rb') as stream:
            for line, raw in enumerate(stream, 1):
                row = parse(raw)
                flags = set()
                for payload in evidence(row):
                    found = True
                    for text in strings(payload):
                        flags.update(indicators(text, arm, approved, blocked, workspace))
                for flag in sorted(flags):
                    print(f'{flag} line {line}')
                    suspect = True
    except (ValueError, OSError, RecursionError):
        print(f'unsupported or unreadable line {line}')
        return 1
    if not found:
        print('missing tool evidence')
        return 1
    if suspect:
        return 1
    print('No indicators in supplied tool evidence; manual review required.')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('inputs')
    check.add_argument('root', type=Path)
    check.add_argument('--sha256')
    review = commands.add_parser('transcript')
    review.add_argument('--arm', choices=('baseline', 'lite'), required=True)
    review.add_argument('--run-root')
    review.add_argument('path', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'transcript':
            return transcript(args.path, args.arm, args.run_root)
        inputs(args.root, args.sha256)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, IndexError):
        print('Invalid or unreadable inputs')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
