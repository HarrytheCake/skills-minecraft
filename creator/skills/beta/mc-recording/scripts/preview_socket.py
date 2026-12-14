"""Read the game's single-message preview frames, never editor commands or MCP credentials."""
import base64
import hashlib
import os
from pathlib import Path
import re
import socket
import struct
import time

GAME = ('127.0.0.1', 8765)
HEADER = struct.Struct('>BBIqHH')
MAGIC = b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11'


def connect(sock, reader, token):
    if not re.fullmatch(rb'[0-9a-f]{64}', token):
        raise ValueError('unexpected game token format')
    key = base64.b64encode(os.urandom(16))
    sock.sendall(b'GET /ws?token=' + token + b' HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n'
                 b'Connection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\n'
                 b'Sec-WebSocket-Key: ' + key + b'\r\n\r\n')
    if not reader.readline(512).startswith(b'HTTP/1.1 101 '):
        raise ValueError('game refused preview connection')
    fields = {}
    for _ in range(32):
        line = reader.readline(1024)
        if line == b'\r\n':
            break
        name, sep, value = line.partition(b':')
        if not sep or not line.endswith(b'\r\n'):
            raise ValueError('bad preview handshake')
        fields[name.lower()] = value.strip()
    else:
        raise ValueError('oversized preview handshake')
    expected = base64.b64encode(hashlib.sha1(key + MAGIC).digest())
    if (fields.get(b'sec-websocket-accept') != expected or fields.get(b'upgrade', b'').lower() != b'websocket'
            or fields.get(b'connection', b'').lower() != b'upgrade'):
        raise ValueError('invalid preview handshake')


def read_exact(reader, size):
    data = reader.read(size)
    if len(data) != size:
        raise ValueError('game preview ended early')
    return data


def messages(reader, deadline):
    while time.monotonic() < deadline:
        opcode, length = read_exact(reader, 2)
        if opcode not in (0x81, 0x82) or length > 127:
            raise ValueError('closed or unsupported game socket frame')
        if length >= 126:
            length = int.from_bytes(read_exact(reader, 2 if length == 126 else 8), 'big')
        if length > 16 * 1024 * 1024:
            raise ValueError('oversized preview message')
        data = read_exact(reader, length)
        if opcode == 0x81:
            continue
        if len(data) <= HEADER.size:
            raise ValueError('short preview frame')
        codec, flags, _, pts, w, h = HEADER.unpack_from(data)
        if codec != 2:
            raise ValueError('H.264 required; check FFmpeg inside the game directory')
        if pts < 0 or not (0 < w <= 4096 and 0 < h <= 4096) or flags not in (0, 1):
            raise ValueError('invalid preview header')
        yield pts, (w, h), bool(flags), data[HEADER.size:]
    raise ValueError('timed out waiting for the requested preview duration')


def frames(seconds):
    default = Path.home() / '.immersivecinematics/webui-token'
    path = Path(os.environ.get('IC_WEBUI_TOKEN_FILE') or default)
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError('check the selected game’s local WebUI token file')
    with path.open('rb') as source:
        token = source.read(128).strip()
    with socket.create_connection(GAME, timeout=5) as sock, sock.makefile('rb') as reader:
        connect(sock, reader, token)
        yield from messages(reader, time.monotonic() + seconds + 10)
