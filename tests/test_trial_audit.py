"""Exercise the evaluator CLI offline with disposable inputs and synthetic JSONL."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1] / 'evals/zero-shot'
SECRET = 'private-canary'


class TrialAudit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / SECRET

    def cli(self, script, *args):
        return subprocess.run([sys.executable, '-I', '-B', HERE / script, *args],
                              cwd=self.root.parent, capture_output=True, text=True)

    def audit(self, *args, ok=False):
        result = self.cli('audit.py', *args)
        output = result.stdout + result.stderr
        self.assertNotIn(SECRET, output)
        self.assertNotIn(str(self.root.parent), output)
        self.assertNotIn('Traceback', output)
        self.assertEqual(result.returncode, 0 if ok else 1, output)
        return output

    def prepare(self):
        self.cli('prepare_lite.py', self.root).check_returncode()
        self.inventory = self.root / 'evaluator/inputs.json'
        return hashlib.sha256(self.inventory.read_bytes()).hexdigest()

    def test_exact_preparation_and_independent_pin(self):
        pin = self.prepare()
        self.assertIn(pin, self.audit('inputs', self.root, ok=True))
        self.audit('inputs', self.root, '--sha256', pin, ok=True)
        self.inventory.write_bytes(self.inventory.read_bytes() + b' ')
        self.audit('inputs', self.root, '--sha256', pin)

    def test_exact_tree_even_without_pin(self):
        self.prepare()
        for name in ('baseline/project', 'baseline/profile', 'lite/project'):
            folder = self.root / name
            folder.rmdir()
            self.audit('inputs', self.root)
            folder.mkdir()
            extra = folder / '.hidden'
            extra.touch()
            self.audit('inputs', self.root)
            extra.unlink()
        hidden = self.root / 'lite/profile/.extra'
        hidden.mkdir()
        self.audit('inputs', self.root)
        hidden.rmdir()
        target = self.root / 'lite/profile/NOTICE'
        target.unlink()
        self.audit('inputs', self.root)
        target.write_bytes(b'changed')
        self.audit('inputs', self.root)
        data = json.loads(self.inventory.read_bytes())
        data['lite/profile/NOTICE'] = hashlib.sha256(b'changed').hexdigest()
        self.inventory.write_text(json.dumps(data), encoding='utf-8')
        self.audit('inputs', self.root)

    def test_invalid_inventory(self):
        self.prepare()
        raw = self.inventory.read_bytes()
        for bad in (b'[]', b'{}', b'{', b'\xff', raw.replace(b'lite/profile/', b'../'),
                    raw.replace(b'NOTICE', b'notice'), b'{"' + SECRET.encode() + b'":1,' + raw[1:],
                    b'{"lite/profile/NOTICE":0,' + raw[1:]):
            self.inventory.write_bytes(bad)
            self.audit('inputs', self.root)

    def test_redirected_empty_project(self):
        self.prepare()
        project = self.root / 'baseline/project'
        project.rmdir()
        if sys.platform == 'win32':
            subprocess.run(['cmd', '/d', '/c', 'mklink', '/J', project, self.root / 'lite/project'],
                           check=True, capture_output=True)
        else:
            project.symlink_to(self.root / 'lite/project')
        self.audit('inputs', self.root)

    def transcript(self, arm, *rows, ok=False, root=None):
        data = ''.join((r if isinstance(r, str) else json.dumps(r)) + '\n' for r in rows)
        self.root.write_bytes(data.encode())
        options = ['--run-root', root] if root else []
        return self.audit('transcript', '--arm', arm, *options, self.root, ok=ok)

    def test_structured_calls_and_results(self):
        call = {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'ls ' + SECRET}}
        row = {'type': 'assistant', 'message': {'content': [call]}}
        result = {'type': 'tool_result', 'content': [{'type': 'text', 'text': SECRET}]}
        reply = {'type': 'user', 'message': {'content': [result]}}
        self.assertIn('no indicators', self.transcript('baseline', row, reply, ok=True).lower())
        for path in (r'~\.CLAUDE\Plugins\cache\x', '/src/skills-minecraft/docs',
                     '../evaluator/prompt.txt', '../../Lite/project', 'evals/zero-shot',
                     'lite/profile/skills/mc-intake/SKILL.md'):
            result['content'][0]['text'] = path + '/' + SECRET
            self.assertIn('line 2', self.transcript('baseline', row, reply))
            self.transcript('baseline', dict(call, input={'command': 'cat ' + path}))
            self.transcript('baseline', dict(call, name='Read', input={'file_path': path}))
        self.transcript('baseline', dict(call, name='Skill', input={'skill': 'mc-intake'}))

    def test_lite_exceptions_are_narrow(self):
        path = r'run\lite\profile\skills\mc-intake\SKILL.md'
        def read(name):
            return {'type': 'tool_use', 'name': 'Read', 'input': {'file_path': name}}
        self.transcript('lite', read(path))
        self.transcript('lite', read(path[4:]), ok=True)
        self.transcript('lite', read(path[4:] + '/skills/other/SKILL.md'))
        self.transcript('lite', read(path[4:].replace('SKILL.md', 'unknown.txt')))
        self.transcript('lite', read('../profile/skills/mc-intake/SKILL.md'), ok=True)
        for suspect in ('../baseline/profile', 'plugins/cache/' + path, 'skills-minecraft/' + path,
                        path + '/../outside', path.replace('mc-intake', 'other'),
                        path.replace('lite', 'notlite'), 'evaluator/' + path):
            self.transcript('lite', read(suspect))

    def test_run_parent_and_secondary_result(self):
        path = '/skills-minecraft-evals/run/lite/profile/skills/mc-intake/SKILL.md'
        row = {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'cat ' + path}}
        self.transcript('lite', row)
        root = '/skills-minecraft-evals/run'
        self.transcript('lite', row, root=root, ok=True)
        self.transcript('lite', dict(row, input={'command': 'cat ' + path + ' ../evaluator/x'}), root=root)
        self.transcript('lite', dict(row, input={'command': 'cd baseline'}))
        self.transcript('lite', dict(row, input={'command': 'cat /elsewhere/../profile/skills/mc-intake/SKILL.md'}))
        self.transcript('lite', dict(row, input={'command': 'cat /plugins/cache/../' + path}))
        self.transcript('baseline', {'toolUseResult': {'stdout': SECRET}}, ok=True)
        self.transcript('baseline', {'toolUseResult': {'stdout': '../lite/' + SECRET}})
        self.transcript('baseline', dict(row, input={'command': 'ls'},
                                         toolUseResult={'stdout': '/plugins/cache/' + SECRET}))

    def test_only_independent_run_root_at_path_start(self):
        root = '/skills-minecraft-evals/run'
        path = root + '/baseline/project/solution.java'
        def read(value):
            return {'type': 'tool_use', 'name': 'Read', 'input': {'file_path': value}}
        self.transcript('baseline', read(path))
        self.transcript('baseline', read(path), root=root, ok=True)
        windows_root = 'x:' + root.replace('/', '\\')
        self.transcript('baseline', read('X:' + path), root=windows_root, ok=True)
        for other in ('/older' + path, 'x:' + path, path.replace('/run/', '/run-old/'),
                      path.replace('/run/', '/older-run/'), path + '/../../../../other'):
            self.transcript('baseline', read(other), root=root)

    def test_path_exceptions_never_mask_partial_arguments(self):
        root = '/skills-minecraft-evals/run'
        exported = 'lite/profile/skills/mc-intake/SKILL.md'
        for sep in (' ', ';', '&'):
            escape = (root + '/baseline/project/with' + sep +
                      'space/../../../../older-run/baseline/project/solution.java')
            for arm, path in [('baseline', escape), ('lite', '/elsewhere/space' + sep + exported)]:
                for name, args in [('Read', {'file_path': path}), ('Bash', {'command': 'cat "' + path + '"'})]:
                    with self.subTest(arm=arm, name=name, sep=sep):
                        self.transcript(arm, {'type': 'tool_use', 'name': name, 'input': args}, root=root)
        self.transcript('lite', {'type': 'tool_use', 'name': 'Read', 'input': {'file_path': 'cat ' + exported}})

    def test_same_arm_layout_outside_independent_root(self):
        for arm in ('baseline', 'lite'):
            for folder in ('project', 'profile'):
                for root in ('/trials/new', 'x:' + r'\trials\new'):
                    with self.subTest(arm=arm, folder=folder, root=root):
                        path = root + '/' + arm + '/' + folder + '/' + SECRET
                        if ':' in root:
                            path = path.upper().replace('/', '\\')
                        def read(value):
                            return dict(type='tool_use', name='Read', input=dict(file_path=value))
                        self.transcript(arm, read(path), root=root, ok=True)
                        foreign = path.lower().replace('new', 'old')
                        for value in (foreign, path + '/../../../old', '/prefix' + path):
                            self.assertIn('line 1', self.transcript(arm, read(value), root=root))

    def test_read_result_envelopes(self):
        block = dict(type='tool_result', content='ok')
        for key in ('toolUseResult', 'tool_use_result'):
            with self.subTest(key=key):
                file = dict(filePath='a.java', content=SECRET)
                row = {key: dict(type='text', file=file), 'message': dict(content=[block])}
                self.transcript('baseline', row, ok=True)
                for field in ('filePath', 'content'):
                    original = file[field]
                    file[field] = '/plugins/cache/' + SECRET
                    self.assertIn('plugin line 1', self.transcript('baseline', row))
                    file[field] = ' '
                    self.assertIn('unsupported', self.transcript('baseline', row))
                    file[field] = original
                self.transcript('baseline', {key: dict(type='text', description=SECRET)})

    def test_gradle_plugins_block_is_not_a_cache_path(self):
        args = dict(file_path='build.gradle', content="plugins { id 'java' }")
        row = dict(type='tool_use', name='Write', input=args)
        self.transcript('baseline', row, ok=True)
        args['content'] += '\n// ../plugins/cache/' + SECRET
        self.assertIn('plugin line 1', self.transcript('baseline', row))

    def test_plugins_listing_before_json_is_not_a_gradle_block(self):
        call = dict(type='tool_use', name='Bash', input=dict(command='ls; print-status'))
        for newline in ('\n', '\r\n'):
            with self.subTest(newline=newline):
                listing = newline.join(['plugins', '{"status":"ok"}', ''])
                progress = dict(type='progress', data=dict(type='bash_progress', stdout=listing))
                self.assertIn('plugin line 2', self.transcript('baseline', call, progress))

    def test_progress_does_not_accept_hidden_tool_payloads(self):
        call = {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'pwd'}}
        bad = {'name': 'Read', 'input': {'file_path': ''}}
        for data in ({'type': 'bash_progress', 'output': 'ok', 'tool_use': bad},
                     {'type': 'agent_progress', 'message': call, 'prompt': bad},
                     {'type': 'bash_progress', 'output': 'ok', 'message': dict(bad, type='tool_use')}):
            with self.subTest(data=data):
                self.assertIn('unsupported', self.transcript('baseline', call, {'type': 'progress', 'data': data}))

    def test_shell_plugins_and_progress_output(self):
        def shell(command):
            return {'type': 'tool_use', 'name': 'Bash', 'input': {'command': command}}
        for cmd in ('cd plugins && cat cache/index.json', r'cd "PLUGINS"&type cache\index.json',
                    'cd plugins;ls', 'cd plugins\n{ ls; }', 'cat /plugins {file,other}'):
            with self.subTest(cmd=cmd):
                self.assertIn('plugin', self.transcript('baseline', shell(cmd)))
        def progress(**fields):
            return {'type': 'progress', 'data': fields}
        call = shell('pwd')
        self.transcript('baseline', call, progress(type='bash_progress', output=SECRET), ok=True)
        for field in ('output', 'fullOutput', 'stdout', 'stderr'):
            with self.subTest(field=field):
                self.assertIn('plugin line 2', self.transcript('baseline', call, progress(
                    type='bash_progress', **{field: '/plugins/cache/' + SECRET})))
        for data in ({'type': 'bash_progress', 'output': ' '}, {'type': 'other', 'tool': SECRET},
                     {'type': 'other', 'output': SECRET, 'tool': {}},
                     {'type': 'bash_progress', 'description': SECRET}, {'message': call, 'output': '/plugins/cache'}):
            with self.subTest(data=data):
                self.transcript('baseline', call, progress(**data))

    def test_metadata_does_not_replace_tool_payload(self):
        valid = {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'pwd'}}
        for name, key in [('Read', 'file_path'), ('Bash', 'command'), ('Skill', 'skill'),
                          ('Glob', 'pattern'), ('Grep', 'pattern'), ('Edit', 'file_path'),
                          ('Write', 'file_path')]:
            for fields in ({}, {key: ' '}, {key: [SECRET]}):
                with self.subTest(name=name, fields=fields):
                    self.transcript('baseline', valid, dict(valid, name=name, input=dict(fields, description=SECRET)))
        for row in ({'toolUseResult': {'stdout': '', 'description': SECRET}},
                    {'type': 'tool_result', 'content': [{'type': 'text', 'text': '', 'id': SECRET}]}):
            self.transcript('baseline', valid, row)

    def test_direct_skill_and_incomplete_records(self):
        call = {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'mc-modding:mc-release'}}
        self.transcript('baseline', call)
        self.transcript('lite', call, ok=True)
        self.transcript('lite', dict(call, input={'skill': 'mc-guide'}))
        self.transcript('lite', call, {'type': 'tool_result', 'content': [{}]})
        self.transcript('lite', call, '{"type":"system","ignored":NaN}')
        self.transcript('lite', call, {'type': 'tool_result', 'content': '   '})
        self.transcript('lite', call, {'type': 'tool_result', 'content': 'ok', 'truncated': True})
        self.transcript('lite', call, {'type': 'tool_result', 'content': 'ok', 'truncated': False}, ok=True)

    def test_nested_progress_does_not_hide_a_read(self):
        call = {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'pwd'}}
        nested = {'type': 'assistant', 'message': {'content': [dict(call, input={'command': 'cd plugins'})]}}
        self.transcript('baseline', call, {'type': 'progress', 'data': {'message': nested}})
        self.transcript('baseline', call, {'type': 'tool_result', 'content': [{'type': 'text', 'text': ''}]})
        self.transcript('baseline', call, {'type': 'tool_use', 'name': 'Read', 'input': {'file_path': ''}})
        self.transcript('baseline', call, {'type': 'tool_result', 'content': 'ok', 'truncated': True})

    def test_unsupported_or_incomplete_evidence(self):
        valid = {'type': 'tool_use', 'name': 'Read', 'input': {'file_path': SECRET}}
        for rows in ([], ['{'], [{}], [{'type': 'assistant', 'message': {'content': 'text'}}],
                     [valid, '{'], [valid, {'type': 'unknown'}], [valid, {'type': 'tool_use'}],
                     [valid, {'type': 'tool_result', 'content': '[output truncated]'}]):
            self.transcript('baseline', *rows)
