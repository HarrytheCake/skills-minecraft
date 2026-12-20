import io
import os
import runpy
import subprocess
from contextlib import redirect_stderr
from unittest.mock import patch
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / 'skills/dev/mc-porting/scripts/yarn2moj.py'
TINY = '''tiny\t2\t0\traw\tyarn\tmoj
c\ta\tnet/minecraft/Old\tnet/minecraft/New
\tm\t(I)V\tx\tstep\ttick
\tm\t([Lb;I[[Ljava/lang/String;)Lb;\ty\tstep\tadvance
\tf\t[Lb;\tz\titems\tstack
\tm\t()V\tw\tstart\tbegin
c\tb\tnet/minecraft/Item\tnet/minecraft/Part
'''


class YarnStrings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.java = self.root / 'src/Example.java'
        self.java.parent.mkdir()
        self.mapping = self.root / 'names.tiny'
        self.mapping.write_text(TINY, encoding='utf8')

    def scan(self, source, status=1, *, directory=False, target='moj'):
        self.java.write_text(source, encoding='utf8')
        before = self.java.read_bytes()
        result = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT),
                                 '.' if directory else str(self.java), '--mappings', 'names.tiny',
                                 '--from', 'yarn', '--to', target], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(self.java.read_bytes(), before)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        self.assertNotIn('Traceback', result.stderr)
        if status == 2:
            self.assertIn('error:', result.stderr)
        return result.stdout

    def test_single_target_and_overloads(self):
        out = self.scan('''import net.minecraft.New;
@Mixin(New.class) interface Example {
    @Inject(method = {"step(I)V", /* ignored */ "step", "begin"}, at=@At("HEAD"))
    void hook();
    @Accessor(value = "items") Object get();
    @Invoker("start") void call();
}''')
        self.assertIn('Example.java:3: step(I)V -> candidate tick(I)V', out)
        self.assertIn('step -> manual review', out)
        self.assertIn('items -> candidate stack', out)
        self.assertIn('start -> candidate begin', out)
        self.assertEqual(len(out.splitlines()), 4)

    def test_manual_only(self):
        out = self.scan('''@Mixin(net.minecraft.New.class) class Example {
@Inject(method="start", at=@At(value="FIELD", target="Lnet/minecraft/Old;items:[Lnet/minecraft/Item;"), remap=false)
@Invoker("start" + SUFFIX)
@Inject(method=NAME, at=@At(value="INVOKE", target="Lother/Old;step(I)V"))
@At(value="INVOKE", target="Lnet/minecraft/New;step*")
@Accessor("items", remap = false) Object get();
}''')
        self.assertEqual(out.count('manual review'), 7, out)
        self.assertNotIn('candidate', out)
        for value in ('other.New.class', 'net.minecraft.New.class, remap=false',
                      '{net.minecraft.New.class, other.New.class}'):
            out = self.scan('@Mixin(' + value + ') interface Example { @Invoker("start") void run(); }')
            self.assertIn('manual review', out)

    def test_unsupported_and_incomplete(self):
        source = '''@Mixin(net.minecraft.New.class) interface Example {
@At(value="CUSTOM", target="Lnet/minecraft/Old;step(I)V")
@Inject(method="items:[Lnet/minecraft/Item;", at=@At("HEAD"))
@Invoker("start") void run();
}'''
        self.mapping.write_text(TINY.replace('begin', ''), encoding='utf8')
        out = self.scan(source)
        self.assertEqual(out.count('manual review'), 3, out)

    def test_no_hits(self):
        self.scan(r'''@Mixin(net.minecraft.New.class) class Example {
// @Invoker("start")
/* @Accessor("items") */
String s = "@Invoker(\\"start\\")";
String block = """
@Accessor("items")
""";
@Other(method="step")
@Inject(method="tick(I)V", at=@At(value="FIELD", target="Lnet/minecraft/New;stack:[Lnet/minecraft/Part;"))
void run() {}
}''', 0)

    def test_bad_input_and_conflicts(self):
        source = '@Mixin(net.minecraft.New.class) interface Example { @Invoker("start") void run(); }'
        self.scan(source, 2, target='missing')
        self.scan('@At(', 2)
        self.scan('/* @Invoker("start")', 2)
        for bad in ('tiny 2', TINY + '\tgarbage', TINY + 'c\ta\tb\tc',
                    TINY + '\tm\t(\tx\ty\tz', TINY + '\tf\tI'):
            self.mapping.write_text(bad, encoding='utf8')
            self.scan(source, 2)
        self.mapping.write_text(TINY.replace('c\tb', '\tm\t()V\tq\tstart\tother\nc\tb'), encoding='utf8')
        self.assertIn('manual review', self.scan(source))

    def test_contradictory_raw_member(self):
        source = '@Mixin(net.minecraft.New.class) interface Example { @Invoker("start") void run(); }'
        for row in ('\tm\t()V\tw\tlaunch\tother', '\tf\t[Lb;\tz\tmore\tother'):
            self.mapping.write_text(TINY.replace('c\tb', row + '\nc\tb'), encoding='utf8')
            self.scan(source, 2)

    def test_qualified_injector_requires_matching_context_but_at_is_independent(self):
        source = '''class Example {
@Inject(method="Lnet/minecraft/Old;step(I)V",
        at=@At(value="INVOKE", target="Lnet/minecraft/Old;start()V")) void run() {}
}'''
        for prefix in ('', '@Mixin(other.External.class)', '@Mixin(net.minecraft.Part.class)'):
            out = self.scan(prefix + source)
            self.assertIn('step(I)V -> manual review', out)
            self.assertIn('candidate Lnet/minecraft/New;begin()V', out)
        out = self.scan('@Mixin(net.minecraft.New.class)' + source)
        self.assertIn('candidate Lnet/minecraft/New;tick(I)V', out)

    def test_inaccessible_module_is_input_error(self):
        self.java.write_text('class Example {}', encoding='utf8')
        blocked = self.root / 'blocked'
        blocked.mkdir()
        scandir = os.scandir

        def visit(path):
            if Path(path) == blocked:
                raise PermissionError('blocked module')
            return scandir(path)

        args = [str(SCRIPT), str(self.root), '--mappings', str(self.mapping),
                '--from', 'yarn', '--to', 'moj']
        errors = io.StringIO()
        with patch.object(sys, 'argv', args), patch.object(os, 'scandir', visit), redirect_stderr(errors):
            with self.assertRaises(SystemExit) as exit_status:
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(exit_status.exception.code, 2)
        self.assertIn('blocked module', errors.getvalue())

    def test_qualified_targets(self):
        out = self.scan('''@At(value="INVOKE",
            target="Lnet/minecraft/Old;step([Lnet/minecraft/Item;I[[Ljava/lang/String;)Lnet/minecraft/Item;")
@At(value="FIELD", target="Lnet/minecraft/New;items:[Lnet/minecraft/Item;")''', directory=True)
        self.assertIn('src/Example.java:2:', out)
        self.assertIn('candidate Lnet/minecraft/New;advance([Lnet/minecraft/Part;I[[Ljava/lang/String;)Lnet/minecraft/Part;', out)
        self.assertIn('candidate Lnet/minecraft/New;stack:[Lnet/minecraft/Part;', out)
