"""Offline checks for common inline Markdown links, images, heading anchors and AUTO markers.

Skips external URLs, code examples, reference-style links, HTML and cross-file fragments.
Use GitHub's rendered preview for those and for unusual Markdown or heading syntax.
"""
import argparse
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works under python -I
from update_readme import prose, sections  # noqa: E402

LINK = re.compile(r'\]\((?:<([^>]+)>|((?:[^\s()]|\([^()]*\))+))(?:\s+"[^"]*")?\)')


def issues(path, text):
    sections(text)
    headings = set()
    links = []
    for offset, line in prose(text):
        heading = re.match(r'^ {0,3}#{1,6}\s+(.+)', line)
        if heading:
            title = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', heading[1])
            slug = re.sub(r'[^\w -]', '', title.strip().lower()).replace(' ', '-')
            anchor = slug
            i = 0
            while anchor in headings:
                i += 1
                anchor = f'{slug}-{i}'
            headings.add(anchor)
        inline = re.sub(r'(`+).*?\1', 'code', line)
        for match in LINK.finditer(inline):
            links.append((offset, match[1] or match[2]))
    errors = []
    for offset, target in links:
        url = urlsplit(target)
        if url.scheme or url.netloc:
            continue
        if url.path:
            local = unquote(url.path)
            if local.startswith('/') or '\\' in local or not (path.parent / local).exists():
                errors.append((offset, f'missing or non-relative path: {target}'))
        elif url.fragment and unquote(url.fragment) not in headings:
            errors.append((offset, f'unknown heading: {target}'))
    messages = []
    for offset, message in errors:
        number = text.count('\n', 0, offset) + 1
        messages.append(f'{path.name}:{number}: {message}')
    return messages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('readmes', nargs='+', type=Path)
    args = parser.parse_args()
    errors = []
    for path in args.readmes:
        try:
            errors.extend(issues(path, path.read_text(encoding='utf-8-sig')))
        except (OSError, ValueError) as exc:
            errors.append(f'{path.name}: {exc}')
    if errors:
        sys.exit('\n'.join(errors))
    print(f'PASS: {len(args.readmes)} README(s), local checks only')


if __name__ == '__main__':
    main()
