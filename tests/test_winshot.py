import ctypes as c
import importlib.util
import io
import os
import struct
import zlib
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path, PureWindowsPath

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/dev/mc-dev-client-test/scripts/winshot.py'


spec = importlib.util.spec_from_file_location('winshot', SCRIPT)
shot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shot)


class WinshotTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / 'frame.png'
        self.args = ['--hwnd', '0x1234', '--pid', '42', '--out', str(self.out)]
        dll = patch.object(c, 'WinDLL', create=True)
        self.kernel = dll.start().return_value
        self.addCleanup(dll.stop)
        self.kernel.GetDriveTypeW.return_value = 3
        self.kernel.GetFileAttributesW.side_effect = lambda p: (
            0xffffffff if p.endswith('.png') and not self.out.exists() else 16)
        error = patch.object(c, 'get_last_error', return_value=2, create=True)
        error.start()
        self.addCleanup(error.stop)
        # Simulate Windows' non-replacing rename on every host.
        rename = os.rename

        def publish(src, dst):
            if Path(dst).exists():
                raise FileExistsError
            rename(src, dst)

        move = patch.object(os, 'rename', side_effect=publish)
        move.start()
        self.addCleanup(move.stop)

    def test_preview(self):
        result = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), *self.args],
                                cwd=self.out.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('preview', result.stdout.lower())
        self.assertFalse(list(self.out.parent.iterdir()))

    def invoke(self, platform, worker):
        errors = io.StringIO()
        with patch.object(sys, 'platform', platform), patch.object(subprocess, 'run', worker):
            with redirect_stderr(errors), redirect_stdout(io.StringIO()):
                status = shot.main(self.args + ['--capture'])
        self.assertNotIn(str(self.out), errors.getvalue())
        return status, errors.getvalue()

    def test_nonlocal_and_stream_paths(self):
        for path in [r'\\host\share\frame.png', 'file:stream.png']:
            with self.subTest(path=path), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                shot.main(self.args[:-1] + [path])

    def test_drive_before_output_access(self):
        worker = Mock(return_value=subprocess.CompletedProcess([], 1))
        root = PureWindowsPath('Z:', '/')
        self.args[-1] = str(root / 'folder' / 'frame.png')
        for kind in (0, 1, 4):
            self.kernel.GetDriveTypeW.return_value = kind
            with self.subTest(kind=kind), patch.object(Path, 'exists', return_value=False) as probe:
                self.assertNotEqual(self.invoke('win32', worker)[0], 0)
                probe.assert_not_called()
                self.kernel.GetDriveTypeW.assert_called_with(str(root))
                self.kernel.GetFileAttributesW.assert_not_called()
                worker.assert_not_called()

    def test_stop_at_redirected_parent(self):
        worker = Mock(return_value=subprocess.CompletedProcess([], 1))
        link = PureWindowsPath('C:', '/', 'link')
        self.args[-1] = str(link / 'child' / 'frame.png')
        self.kernel.GetFileAttributesW.side_effect = [0x410]
        with patch.object(Path, 'exists', return_value=False) as probe:
            self.assertNotEqual(self.invoke('win32', worker)[0], 0)
            probe.assert_not_called()
        self.kernel.GetFileAttributesW.assert_called_once_with(str(link))
        worker.assert_not_called()

    def test_direct_worker(self):
        worker = Mock(side_effect=subprocess.TimeoutExpired('capture', 10))
        with patch.object(sys, '_base_executable', 'base.exe', create=True):
            self.invoke('win32', worker)
        self.assertEqual(worker.call_args.args[0][0], 'base.exe')

    def test_partial_write_removed(self):
        frame = shot.png(2, 1, bytes.fromhex('0000ff00 00ff0000'))
        worker = Mock(return_value=subprocess.CompletedProcess([], 0, frame))
        original = Path.open

        def broken(path, mode):
            stream = original(path, mode)
            write = stream.write

            def fail(data):
                write(data[:4])
                raise OSError('full')

            stream.write = fail
            return stream

        with patch.object(Path, 'open', broken):
            self.assertNotEqual(self.invoke('win32', worker)[0], 0)
        self.assertFalse(list(self.out.parent.iterdir()))

    def test_exclusive_write_after_worker(self):
        frame = shot.png(2, 1, bytes.fromhex('0000ff00 00ff0000'))

        def race(*args, **kwargs):
            self.out.write_bytes(b'new arrival')
            return subprocess.CompletedProcess(args, 0, frame)

        self.assertIn('exists', self.invoke('win32', race)[1])
        self.assertEqual(self.out.read_bytes(), b'new arrival')
        self.out.unlink()
        worker = Mock(return_value=subprocess.CompletedProcess([], 1, frame))
        self.assertNotEqual(self.invoke('win32', worker)[0], 0)
        self.assertFalse(self.out.exists())
        worker.return_value = subprocess.CompletedProcess([], 0, frame)
        self.assertEqual(self.invoke('win32', worker)[0], 0)
        self.assertEqual(self.out.read_bytes(), frame)

    def test_refusal_and_timeout(self):
        worker = Mock(side_effect=subprocess.TimeoutExpired('capture', 10))
        self.assertIn('Windows', self.invoke('linux', worker)[1])
        worker.assert_not_called()
        self.assertIn('timed out', self.invoke('win32', worker)[1])
        self.assertFalse(self.out.exists())
        self.out.write_bytes(b'keep')
        worker.reset_mock()
        self.assertIn('exists', self.invoke('win32', worker)[1])
        worker.assert_not_called()
        self.assertEqual(self.out.read_bytes(), b'keep')


class SyntheticWindow(unittest.TestCase):
    def setUp(self):
        # One simulated OS; never load a native DLL, even on Windows.
        self.api = api = Mock()
        dll = patch.object(c, 'WinDLL', return_value=api, create=True)
        dll.start()
        self.addCleanup(dll.stop)
        api.OpenProcess.return_value = 77
        api.WaitForSingleObject.return_value = 258
        api.GetAncestor.return_value = 0x1234
        api.IsIconic.return_value = False
        self.image = 'javaw.exe'
        self.pids = [42, 42]
        self.size = (2, 2)
        self.pixels = bytes.fromhex('0000ff00 00ff0000 ff000000 ffffff00')

        def image(handle, flags, buffer, length):
            buffer.value = self.image
            return True

        def owner(hwnd, pid):
            pid._obj.value = self.pids.pop(0)
            return 5

        def rect(hwnd, box):
            box._obj.right, box._obj.bottom = self.size
            return True

        def dib(dc, info, usage, bits, section, offset):
            self.height = struct.unpack_from('<i', c.string_at(info, 12), 8)[0]
            self.buffer = c.create_string_buffer(self.pixels)
            bits._obj.value = c.addressof(self.buffer)
            return 88

        api.QueryFullProcessImageNameW.side_effect = image
        api.GetWindowThreadProcessId.side_effect = owner
        api.GetClientRect.side_effect = rect
        api.CreateDIBSection.side_effect = dib
        api.SelectObject.return_value = 99

    def test_png(self):
        data = shot.capture(0x1234, 42)
        self.assertLess(self.height, 0)  # request top-down rows
        self.assertEqual(struct.unpack_from('>IIBB', data, 16), (2, 2, 8, 2))
        self.assertEqual(zlib.decompress(data[41:]), bytes.fromhex('00 ff0000 00ff00 00 0000ff ffffff'))
        self.api.PrintWindow.assert_called_once_with(0x1234, self.api.CreateCompatibleDC.return_value, 1)
        self.api.DeleteObject.assert_called_once_with(88)
        self.api.DeleteDC.assert_called_once()
        self.api.CloseHandle.assert_called_once_with(77)

    def test_invalid_target(self):
        for name, result in [('IsWindow', False), ('IsWindowVisible', False), ('IsIconic', True),
                             ('GetAncestor', 5), ('WaitForSingleObject', 0)]:
            with self.subTest(name=name):
                self.pids = [42]
                fn = getattr(self.api, name)
                previous = fn.return_value
                fn.return_value = result
                with self.assertRaises(ValueError):
                    shot.capture(0x1234, 42)
                fn.return_value = previous
        self.pids = [17]
        with self.assertRaises(ValueError):
            shot.capture(0x1234, 42)
        self.pids = [42]
        self.size = (8192, 8192)
        with self.assertRaises(ValueError):
            shot.capture(0x1234, 42)
        self.image = 'other.exe'
        with self.assertRaises(ValueError):
            shot.capture(0x1234, 42)
        self.api.PrintWindow.assert_not_called()

    def assert_rejected_frame(self):
        with self.assertRaises(ValueError):
            shot.capture(0x1234, 42)
        self.api.DeleteObject.assert_called_once_with(88)
        self.api.DeleteDC.assert_called_once()
        self.api.CloseHandle.assert_called_once_with(77)

    def test_owner_changed(self):
        self.pids = [42, 17]
        self.assert_rejected_frame()

    def test_failed_print(self):
        self.api.PrintWindow.return_value = False
        self.assert_rejected_frame()

    def test_uniform_rgb_ignores_alpha(self):
        self.pixels = bytes.fromhex('11223300 112233ff') * 2
        self.assert_rejected_frame()
