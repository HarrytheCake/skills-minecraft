"""Synthetic IC messages only; no live game, account or desktop access."""
import base64
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-recording/scripts'
sys.path.insert(0, str(SCRIPTS))
import preview_socket as ws
import record_take as take


def message(payload, timestamp, key=False, codec=2):
    data = struct.pack('>BBIqHH', codec, int(key), 10, timestamp, 160, 90) + payload
    return b'\x82\x7e' + struct.pack('>H', len(data)) + data


class Recording(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.output = self.root / 'new.mp4'

    def test_preview_and_existing_path_never_connect(self):
        with patch('preview_socket.socket.create_connection') as connect, patch.object(
                sys, 'argv', ['record_take.py', str(self.output), '--seconds', '5']):
            take.main()
            self.assertFalse(self.output.exists())
            self.output.touch()
            with self.assertRaises(ValueError):
                take.record(self.output, 1)
            connect.assert_not_called()

    def test_socket_only_to_game_and_no_token_echo(self):
        path = self.root / 'token'
        path.write_text('b' * 64)
        with patch.dict(os.environ, IC_WEBUI_TOKEN_FILE=str(path)), patch('preview_socket.socket.create_connection') as dial:
            sock = dial.return_value.__enter__.return_value
            sock.makefile.return_value.__enter__.return_value = io.BytesIO(b'HTTP/1.1 302 Redirect\r\n')
            with self.assertRaises(ValueError) as error:
                next(ws.frames(2))
            dial.assert_called_once_with(('127.0.0.1', 8765), timeout=5)
            self.assertNotIn('b' * 64, str(error.exception))
            sock.sendall.assert_called_once()

    def test_frame_limit_disconnect_and_rgba(self):
        for data in [b'\x82\x7f' + bytes([1]) * 8, b'\x88\x00', b'\x82\x04x',
                     message(b'x', 2, codec=1), b'\x02\x01x', b'\x82\x82']:
            with self.assertRaises(ValueError):
                next(ws.messages(io.BytesIO(data), time.monotonic() + 1))

    def test_rejects_missing_keyframe_and_stalled_timing(self):
        frame = b'\0\0\1\x67\x42\0\x1f\0\0\1\x68\x01\0\0\1\x65\x88'
        for data in [[], [(0, (160, 90), False, frame)], [(0, (160, 90), True, b'bad')],
                     [(0, (160, 90), True, frame), (300000, (160, 90), False, frame)]]:
            with self.assertRaises(ValueError):
                take.capture(iter(data), io.BytesIO(), 1)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg not installed')
    def test_websocket_to_timestamped_mp4(self):
        stream = subprocess.check_output(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
            'testsrc2=size=160x90:rate=24', '-frames:v', '25', '-c:v', 'libx264', '-profile:v', 'baseline',
            '-tune', 'zerolatency', '-x264-params', 'aud=1', '-f', 'h264', 'pipe:1'])
        units = re.split(rb'(?=\x00\x00\x00\x01\x09)', stream)[1:]
        self.assertEqual(len(units), 25)
        key = base64.b64encode(b'x' * 16)
        accept = base64.b64encode(hashlib.sha1(key + ws.MAGIC).digest())
        wire = (b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                b'Sec-WebSocket-Accept: ' + accept + b'\r\n\r\n\x81\x02{}')
        for i, unit in enumerate(units):
            wire += message(unit, 125000 + round(i * 1000000 / 24) + (i % 2) * 3000, i == 0)
        path = self.root / 'webui-token'
        path.write_text('a' * 64)
        with patch.dict(os.environ, IC_WEBUI_TOKEN_FILE=str(path)), patch('preview_socket.os.urandom', return_value=b'x'*16), \
                patch('preview_socket.socket.create_connection') as dial:
            sock = dial.return_value.__enter__.return_value
            sock.makefile.return_value.__enter__.return_value = io.BytesIO(wire)
            take.record(self.output, 1)
        self.assertTrue(self.output.is_file())
        self.assertEqual({p.name for p in self.root.iterdir()}, {'webui-token', 'new.mp4'})
