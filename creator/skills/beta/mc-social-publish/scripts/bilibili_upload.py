"""Bilibili Open Platform video transfer. The caller handles approval and archive submission."""
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import time
from urllib.parse import urlencode


BASE = '/arcopen/fn/archive/video'
HOST = 'openupos.bilivideo.com'
PART_BYTES = 10 * 1024 * 1024
MAX_BYTES = 4 * 1024 ** 3
MAX_REPLY = 64 * 1024


def _send(token, number, chunk):
    # This endpoint authenticates solely with the upload token. Never redirect,
    # forward the member API's headers, or include URLs or reply text in errors.
    query = urlencode({'upload_token': token, 'part_number': number})
    for attempt in range(3):
        if attempt:
            time.sleep(attempt)
        try:
            with closing(HTTPSConnection(HOST, timeout=120)) as conn:
                conn.request('POST', '/video/v2/part/upload?' + query, body=chunk,
                             headers={'Content-Type': 'application/octet-stream'})
                response = conn.getresponse()
                if response.status in (408, 500, 502, 503, 504):
                    continue
                if response.status != 200:
                    raise ValueError(f'Bilibili part {number} failed (HTTP {response.status})')
                raw = response.read(MAX_REPLY + 1)
        except (HTTPException, OSError):
            continue
        if len(raw) > MAX_REPLY:
            raise ValueError(f'oversized response for Bilibili part {number}')
        try:
            result = json.loads(raw)
        except (ValueError, RecursionError):
            raise ValueError(f'unreadable response for Bilibili part {number}') from None
        if not isinstance(result, dict) or type(result.get('code')) is not int:
            raise ValueError(f'invalid response for Bilibili part {number}')
        if result['code'] != 0:
            raise ValueError(f"Bilibili part {number} rejected (code {result['code']})")
        return
    raise ValueError(f'Bilibili part {number} failed after three attempts')


def upload(client, video: Path, *, progress=None) -> str:
    """Transfer an approved staged MP4 and return its private upload token after merge."""
    if video.suffix.lower() != '.mp4' or video.is_symlink() or not video.is_file():
        raise ValueError('expected a regular staged MP4')
    with video.open('rb') as stream:
        initial = os.fstat(stream.fileno())
        total = initial.st_size
        if not 0 < total <= MAX_BYTES:
            raise ValueError('Bilibili expects a nonempty video up to 4 GB')
        body = json.dumps({'name': video.name, 'utype': '0'}).encode()
        data = client.request('POST', BASE + '/init', body=body)
        token = data.get('upload_token') if isinstance(data, dict) else None
        if not isinstance(token, str) or not token.strip() or not token.isprintable() or len(token) > 4096:
            raise ValueError('invalid Bilibili upload token')
        for number, offset in enumerate(range(0, total, PART_BYTES), 1):
            length = min(PART_BYTES, total - offset)
            chunk = stream.read(length)
            if len(chunk) != length:
                raise ValueError('staged video truncated during transfer')
            _send(token, number, chunk)
            if progress is not None:
                progress(offset + length, total)
        final = os.fstat(stream.fileno())
        if final.st_size != total or final.st_mtime_ns != initial.st_mtime_ns:
            raise ValueError('staged video changed during transfer')
    # Merging fixes the parts. Never resend or proceed to submission on an ambiguous result.
    client.request('POST', BASE + '/complete', params={'upload_token': token})
    return token
