"""Bounded loopback WebSocket framing and the game's read-only preview protocol."""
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
    upgrade(sock, reader, GAME[1], b'/ws?token=' + token)


def upgrade(sock, reader, port, path=b'/'):
    key = base64.b64encode(os.urandom(16))
    sock.sendall(b'GET ' + path + b' HTTP/1.1\r\nHost: 127.0.0.1:' + str(port).encode() + b'\r\n'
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


def send(sock, data, opcode=0x81):
    if len(data) > 65535:
        raise ValueError('oversized control request')
    mask = os.urandom(4)
    length = bytes([128 + len(data)]) if len(data) < 126 else b'\xfe' + struct.pack('>H', len(data))
    sock.sendall(bytes([opcode]) + length + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))


def receive(reader, sock=None):
    opcode, length = read_exact(reader, 2)
    if opcode not in (0x81, 0x82, 0x89, 0x8a) or length > 127 or (opcode >= 0x89 and length >= 126):
        raise ValueError('closed or unsupported WebSocket frame')
    if length >= 126:
        length = int.from_bytes(read_exact(reader, 2 if length == 126 else 8), 'big')
    if length > 16 * 1024 * 1024:
        raise ValueError('oversized WebSocket message')
    data = read_exact(reader, length)
    if opcode == 0x89 and sock is not None:
        send(sock, data, 0x8a)
    return opcode, data


def messages(reader, deadline, sock=None):
    while time.monotonic() < deadline:
        opcode, data = receive(reader, sock)
        if opcode >= 0x89:
            continue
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


def game_token():
    default = Path.home() / '.immersivecinematics/webui-token'
    path = Path(os.environ.get('IC_WEBUI_TOKEN_FILE') or default)
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError('check the selected game’s local WebUI token file')
    with path.open('rb') as source:
        return source.read(128).strip()


def frames(seconds):
    token = game_token()
    with socket.create_connection(GAME, timeout=5) as sock, sock.makefile('rb') as reader:
        connect(sock, reader, token)
        yield from messages(reader, time.monotonic() + seconds + 10, sock)
