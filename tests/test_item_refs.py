"""Synthetic item metadata only. The PNG entries deliberately aren't images."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

SKILL = Path(__file__).resolve().parents[1] / 'skills/beta/mc-inspect'
sys.path.insert(0, str(SKILL / 'scripts'))
import item_refs

MODEL = 'assets/mock/models/item/'
ITEM = 'assets/mock/items/'
PNG = 'assets/mock/textures/item/icon.png'
FLAT = {'parent': 'item/generated', 'textures': {'layer0': 'mock:item/icon'}}


class References(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.jar = self.folder / 'private-archive.jar'

    def write(self, entries):
        with zipfile.ZipFile(self.jar, 'w', zipfile.ZIP_DEFLATED) as jar:
            for name, value in entries.items():
                jar.writestr(name, value if isinstance(value, bytes) else json.dumps(value))

    def rows(self):
        return {r['item']: r for r in item_refs.scan(self.jar, ['gear'])['results']}

    def test_copied_skill_terms_order_and_privacy(self):
        copy = shutil.copytree(SKILL, self.folder / 'standalone')
        self.write({MODEL + 'gear.json': FLAT, PNG: b'private bytes', MODEL + 'bolt.json': FLAT,
                    MODEL + 'cog.json': FLAT})
        bad = self.folder / 'broken.zip'
        bad.write_bytes(b'not a zip')
        cmd = [sys.executable, '-I', str(copy / 'scripts/item_refs.py'), str(self.jar), str(bad),
               '--term', 'GEAR', '--term', 'cog']
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, '')
        for secret in ('private', 'broken.zip', self.folder.name):
            self.assertNotIn(secret, result.stdout)
        good, failed = json.loads(result.stdout)['archives']
        self.assertIn('error', failed)
        self.assertEqual([r['item'] for r in good['results']], ['mock:cog', 'mock:gear'])
        self.assertTrue(all(r['flat_candidate'] for r in good['results']))

    def test_definition_parent_and_child_alias_without_png_read(self):
        self.write({ITEM + 'gear.json': {'model': {'type': 'minecraft:model', 'model': 'mock:other'}},
                    MODEL + 'gear.json': b'ignored', PNG: b'pixel sentinel',
                    'assets/mock/models/other.json': {'parent': 'mock:base', 'textures': {'ink': 'mock:item/icon'}},
                    'assets/mock/models/base.json': {'parent': 'item/handheld', 'textures': {
                        'layer0': '#base', 'base': '#ink', 'ink': 'mock:missing'}}})
        original = zipfile.ZipFile.open

        def metadata_only(jar, member, *args, **kwargs):
            self.assertTrue(getattr(member, 'filename', member).endswith('.json'))
            return original(jar, member, *args, **kwargs)

        with patch.object(zipfile.ZipFile, 'open', metadata_only):
            row = self.rows()['mock:gear']
        self.assertTrue(row['flat_candidate'])
        self.assertEqual(row['textures'], {'layer0': PNG})
        self.assertEqual(row['models'], ['mock:other', 'mock:base', 'minecraft:item/handheld'])

    def test_not_single_static(self):
        self.write({ITEM + 'gear.json': {'model': {'type': 'model', 'model': 'mock:item/base', 'tints': [{}]}},
                    MODEL + 'base.json': dict(FLAT, overrides=[{}], textures=dict(FLAT['textures'], layer1='mock:absent')),
                    PNG: b'placeholder', PNG + '.mcmeta': {'animation': {}},
                    ITEM + 'gear_dynamic.json': {'model': {'type': 'minecraft:condition'}},
                    MODEL + 'gear_dynamic.json': FLAT,
                    ITEM + 'gear_special.json': {'model': {'type': 'minecraft:special'}},
                    MODEL + 'gear_custom.json': dict(FLAT, loader='mock:loader'),
                    'assets/mock/textures/item/gear_only.png': b'placeholder'})
        rows = self.rows()
        self.assertFalse(any(row['flat_candidate'] for row in rows.values()))
        self.assertEqual(rows['mock:gear']['flags'], ['animation', 'layers', 'overrides', 'tints', 'unresolved'])
        for key, flag in [('dynamic', 'dynamic'), ('special', 'special'), ('custom', 'special'), ('only', 'name-only')]:
            self.assertIn(flag, rows['mock:gear_' + key]['flags'])

    def test_partial_and_invalid(self):
        self.write({MODEL + 'gear_cycle.json': {'parent': 'mock:item/gear_cycle'},
                    MODEL + 'gear_alias.json': dict(FLAT, textures={'layer0': '#layer0'}),
                    MODEL + 'gear_big.json': b' ' * 65537 + json.dumps(FLAT).encode(),
                    MODEL + 'gear_external.json': dict(FLAT, parent='other:item/template'),
                    MODEL + 'gear_bad.json': b'{', MODEL + 'gear_duplicate.json': b'{"a":1,"a":2}',
                    MODEL + 'gear_path.json': dict(FLAT, textures={'layer0': '../secret'}),
                    ITEM + 'gear.json': {'model': []}, MODEL + 'gear.json': FLAT, PNG: b'placeholder'})
        rows = self.rows()
        self.assertEqual(len(rows), 8)
        for row in rows.values():
            self.assertIn('unresolved', row['flags'])
            self.assertFalse(row['flat_candidate'])
        self.assertNotIn('secret', json.dumps(rows))

    def test_limits_and_duplicate_archive_entries(self):
        self.write({MODEL + f'gear{i}.json': FLAT for i in range(40)})
        report = item_refs.scan(self.jar, ['gear'])
        self.assertTrue(report['truncated'])
        self.assertEqual(len(report['results']), 32)
        with warnings.catch_warnings(), zipfile.ZipFile(self.jar, 'a') as jar:
            warnings.simplefilter('ignore', UserWarning)
            jar.writestr(MODEL + 'gear1.json', '{}')
        self.assertIn('error', item_refs.scan(self.jar, ['gear']))
