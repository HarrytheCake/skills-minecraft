"""Generate a release table from a saved Modrinth project versions JSON response, offline."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re


def label(value):
    if not isinstance(value, str) or not value.strip() or any(c in value for c in '\r\n`'):
        raise ValueError('expected a nonempty one-line version or loader')
    return '`' + value.replace('|', r'\|') + '`'


def labels(items):
    if not isinstance(items, list) or not items:
        raise ValueError('expected nonempty game_versions and loaders arrays')
    return ', '.join(sorted({label(value) for value in items}))


def collect(records, project, language):
    if not isinstance(records, list) or not re.fullmatch('[a-zA-Z0-9]+', project):
        raise ValueError('expected a version array and an exact Modrinth project ID')
    rows = []
    for record in records:
        if not isinstance(record, dict) or record.get('project_id') != project:
            raise ValueError('unexpected version entry or different project')
        if record['status'] != 'listed' or not record['files']:
            continue
        version_id = record['id']
        if not re.fullmatch('[a-zA-Z0-9]+', version_id):
            raise ValueError('invalid version ID')
        published = datetime.fromisoformat(record['date_published'].replace('Z', '+00:00'))
        if not published.tzinfo:
            raise ValueError('missing time zone')
        # A release with several loaders and game versions does not prove every combination works.
        url = f'https://modrinth.com/project/{project}/version/{version_id}'
        rows.append((published, f"| [{label(record['version_number'])}]({url}) | {label(record['version_type'])} "
                                f"| {labels(record['game_versions'])} | {labels(record['loaders'])} |"))
    if not rows:
        raise ValueError('no listed files; keep the old section and review the source')
    heading = ('| 已发布版本 | 渠道 | Minecraft | 加载器 |' if language == 'zh-CN' else
               '| Listed version | Channel | Minecraft | Loaders |')
    return '\n'.join([heading, '|---|---|---|---|', *(row for _, row in sorted(rows, reverse=True))]) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('versions', type=Path)
    parser.add_argument('--project', required=True, help='project ID, not the slug')
    parser.add_argument('--lang', choices=['en', 'zh-CN'], default='en')
    parser.add_argument('--out', type=Path, required=True, help='new Markdown fragment')
    args = parser.parse_args()
    try:
        table = collect(json.loads(args.versions.read_text(encoding='utf-8')), args.project, args.lang)
        with args.out.open('x', encoding='utf-8') as output:
            output.write(table)
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
