"""Preview the English and Chinese README status derived from the same manifests as the exports."""
import argparse
import json
from pathlib import Path
import sys

from export_profile import PLUGINS, ROOT, profile_skills

sys.path.insert(0, str(ROOT / 'skills/beta/mc-readme/scripts'))
from check_readme import issues
from update_readme import replace_section, update


def render(root, chinese):
    lite = profile_skills(root, 'lite')
    full = profile_skills(root, 'full')
    manifests = {name: root / source / '.claude-plugin/plugin.json' for name, source in PLUGINS.items()}
    plugins = {name: json.loads(path.read_text(encoding='utf-8')) for name, path in manifests.items()}
    workflow = root / '.github/workflows/check.yml'
    if not workflow.is_file():
        raise ValueError('missing check workflow')
    checks = plugins['mc-modding']['repository'] + '/actions/workflows/' + workflow.name
    unit = '项技能' if chinese else 'skills'
    status = '主分支检查' if chinese else 'Checks on main'
    badges = '\n'.join([
        f'[![{status}]({checks}/badge.svg?branch=main&event=push)]({checks})',
        f'[![Lite: {len(lite)} {unit}](https://img.shields.io/badge/Lite-{len(lite)}%20skills-216e4e)](#lite)',
        f'[![Full: {len(full)} {unit}](https://img.shields.io/badge/Full-{len(full)}%20skills-5145a5)](#full)',
        '[![Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-40536b)](LICENSE)',
    ])
    links = {name: f"[`{name}` {plugins[name]['version']}]({path.relative_to(root).as_posix()})"
             for name, path in manifests.items()}
    heading = ('| 版本 | 当前代码中的插件 | 技能总数 | 其中 Beta |' if chinese else
               '| Profile | Plugins in this checkout | Skills | Of which beta |')
    rows = [heading, '|---|---|---:|---:|']
    for name, skills, packages in [('Lite', lite, links['mc-modding']),
                                   ('Full', full, links['mc-modding'] + ' + ' + links['mc-creator'])]:
        beta = sum(folder.parent.name == 'beta' for folder in skills.values())
        rows.append(f'| **{name}** | {packages} | {len(skills)} | {beta} |')
    return {'badges': badges, 'profiles': '\n'.join(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='refresh generated sections only')
    mode.add_argument('--check', action='store_true', help='fail on a stale README without writing')
    args = parser.parse_args()
    changes = []
    try:
        for name in ('README.md', 'README.zh-CN.md'):
            path = ROOT / name
            before = after = path.read_bytes().decode('utf-8')
            for section, content in render(ROOT, name == 'README.zh-CN.md').items():
                after = replace_section(after, section, content)
            errors = issues(path, after)
            if errors:
                raise ValueError('\n'.join(errors))
            changes.append((path, before, after))
        results = [update(*change, write=args.write, check=args.check) for change in changes]
        if not all(results):
            sys.exit('Preview with python scripts/readme_status.py, then run again with --write.')
        if args.check:
            print('PASS: README status and local links (English, Simplified Chinese)')
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
