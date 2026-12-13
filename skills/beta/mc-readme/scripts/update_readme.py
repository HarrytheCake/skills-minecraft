"""Preview, check or replace a single delimited section in a UTF-8 README."""
import argparse
import difflib
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile

MARKER = re.compile(r'<!-- AUTO:([a-z0-9_-]+):(start|end) -->')


def prose(text):
    """Yield offsets and complete lines outside Markdown backtick and tilde fences."""
    fence = None
    offset = 0
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = None
        else:
            opening = re.match(r'`{3,}|~{3,}', stripped)
            if opening:
                fence = opening.group()
            else:
                yield offset, line
        offset += len(line)
    if fence:
        raise ValueError('unclosed Markdown code fence')


def sections(text):
    spans = {}
    active = None
    for offset, line in prose(text):
        if not line.strip().startswith('<!-- AUTO:'):
            continue
        marker = MARKER.fullmatch(line.rstrip('\r\n'))
        if not marker:
            raise ValueError('malformed AUTO marker; use a line of its own')
        name, side = marker.groups()
        if side == 'start':
            if active or name in spans:
                raise ValueError(f'nested or duplicate section: {name}')
            active = name
            start = offset + len(line)
        else:
            if name != active:
                raise ValueError(f'unmatched end: {name}')
            spans[name] = (start, offset)
            active = None
    if active:
        raise ValueError(f'unclosed section: {active}')
    return spans


def replace_section(text, name, content):
    spans = sections(text)
    if name not in spans:
        raise ValueError(f'missing section: {name}')
    if not content.strip() or '<!-- AUTO:' in content:
        raise ValueError('expected nonempty content without AUTO markers')
    start, end = spans[name]
    newline = '\r\n' if text[:start].endswith('\r\n') else '\n'
    body = newline.join(content.strip('\r\n').splitlines())
    updated = text[:start] + newline + body + newline * 2 + text[end:]
    sections(updated)
    return updated


def update(path, before, after, write=False, check=False):
    if before == after:
        return True
    if write:
        with NamedTemporaryFile(dir=path.parent, delete=False) as output:
            temp = Path(output.name)
        try:
            temp.write_bytes(after.encode('utf-8'))
            shutil.copymode(path, temp)
            if path.is_symlink() or path.read_bytes() != before.encode('utf-8'):
                raise ValueError(f'{path}: symlink or changed during update')
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
        print(f'Updated {path.name}')
        return True
    if check:
        print(f'{path.name}: stale generated content', file=sys.stderr)
        return False
    if sys.platform == 'win32' and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    print(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                       fromfile=path.name, tofile=path.name + ' (preview)')))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('readme', type=Path)
    parser.add_argument('section')
    parser.add_argument('content', type=Path, help='generated Markdown file')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        text = args.readme.read_bytes().decode('utf-8')
        result = replace_section(text, args.section, args.content.read_text(encoding='utf-8'))
        if not update(args.readme, text, result, args.write, args.check):
            sys.exit(1)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
