"""Offline README checks use invented releases and disposable Markdown files."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/beta/mc-readme/scripts'
sys.path.insert(0, str(SCRIPTS))
import check_readme
import collect_status
import update_readme

START = '<!-- AUTO:compatibility:start -->'
END = '<!-- AUTO:compatibility:end -->'


class Readme(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.path = self.project / 'README.md'
        self.record = dict(project_id='demo', status='listed', id='release2', version_number='2.0',
                           version_type='release', date_published='2025-05-01T12:00:00Z',
                           game_versions=['1.21', '1.20.1'], loaders=['forge', 'fabric'], files=[{'primary': True}])

    def run_script(self, name, *args, expected=0):
        process = subprocess.run([sys.executable, str(SCRIPTS / name), *args], cwd=self.project,
                                 capture_output=True)
        self.assertEqual(process.returncode, expected, process.stderr)
        return process

    def test_release_to_bilingual_readme(self):
        snapshot = self.project / 'versions.json'
        snapshot.write_text(json.dumps([self.record, dict(self.record, id='hidden', status='draft'),
                                        dict(self.record, id='noFiles', files=[])]))
        self.run_script('collect_status.py', snapshot, '--project', 'demo', '--out', 'table.md', '--lang', 'zh-CN')
        table = (self.project / 'table.md').read_text(encoding='utf-8')
        self.assertIn('已发布版本', table)
        self.assertIn('project/demo/version/release2', table)
        self.assertEqual(len(table.splitlines()), 3)
        before = f'\ufeff# 标题\r\n{START}\r\nold\r\n{END}\r\nNo newline'.encode()
        self.path.write_bytes(before)
        args = ('update_readme.py', self.path, 'compatibility', 'table.md')
        self.assertIn('已发布版本'.encode(), self.run_script(*args).stdout)
        self.run_script(*args, '--check', expected=1)
        self.assertEqual(self.path.read_bytes(), before)
        self.run_script(*args, '--write')
        after = self.path.read_bytes()
        self.assertTrue(after.startswith(before.split(b'old')[0]))
        self.assertTrue(after.endswith(before.split(b'old')[1]))
        self.assertNotIn(b'\n', after.replace(b'\r\n', b''))
        self.run_script(*args, '--write')
        self.run_script(*args, '--check')
        self.assertEqual(after, self.path.read_bytes())

    def test_changed_document_is_preserved(self):
        self.path.write_text('manual changes')
        with self.assertRaisesRegex(ValueError, 'changed during update'):
            update_readme.update(self.path, 'original', 'generated', write=True)
        self.assertEqual(self.path.read_text(), 'manual changes')
        self.assertEqual(list(self.project.iterdir()), [self.path])

    def test_rejects_missing_or_different_source(self):
        for records in [[], [dict(self.record, status='draft')], [dict(self.record, project_id='other')],
                        [dict(self.record, loaders=[])], [dict(self.record, version_number='v1\n# title')]]:
            with self.subTest(records=records), self.assertRaises(ValueError):
                collect_status.collect(records, 'demo', 'en')

    def test_ambiguous_markers_leave_original_intact(self):
        pair = START + '\n' + END
        fragment = self.project / 'table.md'
        fragment.write_text('generated')
        for source in ['manual note', END, START, pair + '\n' + pair, START + '\n' + pair + '\n' + END,
                       pair.replace('compatibility:end', 'wrong:end'), '```md\n' + pair + '\n```']:
            with self.subTest(text=source):
                self.path.write_text(source)
                self.run_script('update_readme.py', self.path, 'compatibility', fragment, '--write', expected=2)
                self.assertEqual(self.path.read_text(), source)
        for content in ['', '   ', START, '```md\nexample']:
            with self.assertRaises(ValueError):
                update_readme.replace_section(pair, 'compatibility', content)

    def test_local_links_and_translated_headings(self):
        (self.project / 'other doc.md').touch()
        text = ('[jump](#安装) [other](other%20doc.md) [external](https://example.org/)\n'
                '## 安装\n```md\n[skip](example.md)\n```\n`[skip](sample.md)`\n'
                '## 安装\n[second](#安装-1)\n')
        self.assertEqual(check_readme.issues(self.path, text), [])
        errors = check_readme.issues(self.path, text + '![logo](missing.png) [bad](#unknown)\n')
        self.assertEqual(len(errors), 2)
        self.assertIn('missing.png', errors[0])
        self.assertIn('#unknown', errors[1])

    def test_repository_is_in_sync(self):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/readme_status.py'), '--check'],
                                cwd=self.project, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ['README.md', 'README.zh-CN.md']:
            text = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('github.com/badges/shields', text)
            self.assertIn('badge.svg?branch=main&event=push', text)
            self.assertIn('(skills/beta/mc-readme/SKILL.md)', text)
