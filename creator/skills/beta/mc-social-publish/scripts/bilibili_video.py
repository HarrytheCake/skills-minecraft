"""Bilibili Open Platform archive operations for one approved original video."""
import hashlib
import json
from pathlib import Path
import re
import secrets
import struct
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works under python -I
import bilibili_auth
import bilibili_upload

ROOT = '/arcopen/fn/archive/'
BV = r'BV[A-Za-z0-9]{10}'
MAX_COVER = 5 * 1024 * 1024


def session(account):
    client = bilibili_auth.Client.from_env()
    client.verify(account)
    return client


def categories(client):
    groups = client.request('GET', ROOT + 'type/list')
    try:
        result = {str(child['id']): child['name'] for group in groups
                  for child in (group.get('children') or [])
                  if child['parent'] == group['id'] and group['id'] > 0}
    except (TypeError, KeyError, AttributeError):
        raise ValueError('invalid Bilibili category list') from None
    if not result:
        raise ValueError('no second-level Bilibili categories available')
    return result


def dimensions(data, suffix):
    if suffix == '.png' and data.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') and len(data) >= 24:
        return struct.unpack_from('>II', data, 16)
    if suffix in ('.jpg', '.jpeg') and data.startswith(b'\xff\xd8'):
        pos = 2
        while pos + 4 <= len(data) and data[pos] == 255:
            marker = data[pos + 1]
            if marker == 255:
                pos += 1
                continue
            size = int.from_bytes(data[pos + 2:pos + 4], 'big')
            if size < 2 or pos + 2 + size > len(data) or marker in (0xda, 0xd9):
                break
            if marker in (0xc0, 0xc1, 0xc2) and size >= 8:
                height, width = struct.unpack_from('>HH', data, pos + 5)
                return width, height
            pos += 2 + size
    raise ValueError('expected a PNG or JPEG cover with a readable image header')


def cover_file(folder, name):
    if not isinstance(name, str) or Path(name).name != name or re.search(r'[:/\\\r\n]', name):
        raise ValueError('use a cover filename beside the brief')
    path = folder / name
    if path.is_symlink() or not path.is_file():
        raise ValueError('expected a regular local cover')
    with path.open('rb') as stream:
        data = stream.read(MAX_COVER + 1)
    if len(data) > MAX_COVER:
        raise ValueError('Bilibili cover exceeds 5 MiB')
    width, height = dimensions(data, path.suffix.lower())
    if width < 960 or height < 600:
        raise ValueError('Bilibili cover must be at least 960 by 600')
    return {'name': name, 'sha256': hashlib.sha256(data).hexdigest()}, data


def validate(post, video, cover=None):
    if video.stat().st_size > bilibili_upload.MAX_BYTES:
        raise ValueError('Bilibili video exceeds 4 GB')
    if len(post['title']) >= 80 or len(post['description']) >= 250 or len(','.join(post['tags'])) >= 200:
        raise ValueError('Bilibili requires title <80, complete description <250 and joined tags <200 characters')
    if cover is not None:
        post['cover'], _ = cover_file(video.parent, cover)


def upload_cover(client, folder, approved):
    details, data = cover_file(folder, approved['name'])
    if details != approved:
        raise ValueError('cover changed after preview')
    boundary = secrets.token_hex(24)
    ext, mime = ('png', 'png') if data.startswith(b'\x89PNG') else ('jpg', 'jpeg')
    header = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="cover.{ext}"\r\n'
              f'Content-Type: image/{mime}\r\n\r\n')
    body = header.encode() + data + f'\r\n--{boundary}--\r\n'.encode()
    result = client.request('POST', ROOT + 'cover/upload', body=body,
                            content_type='multipart/form-data; boundary=' + boundary)
    url = result.get('url') if isinstance(result, dict) else None
    if not isinstance(url, str) or urlsplit(url).scheme not in ('http', 'https') or not urlsplit(url).hostname:
        raise ValueError('missing Bilibili cover URL')
    return url


def metadata(post):
    return dict(title=post['title'], tid=int(post['category_id']), tag=','.join(post['tags']),
                desc=post['description'], copyright=1, no_reprint=int(post['no_reprint']))


def transfer(client, post, staged, folder):
    if post['category_id'] not in categories(client):
        raise ValueError('select a current second-level Bilibili category')
    payload = metadata(post)
    if 'cover' in post:
        payload['cover'] = upload_cover(client, folder, post['cover'])

    def progress(done, total):
        print(f'Bilibili video transfer: {done}/{total} bytes', file=sys.stderr, flush=True)

    token = bilibili_upload.upload(client, staged, progress=progress)
    return token, json.dumps(payload, ensure_ascii=False).encode('utf-8')


def submit(client, token, body):
    # Never replay this request. A lost response may mean the archive already exists.
    result = client.request('POST', ROOT + 'add-by-utoken', params={'upload_token': token}, body=body)
    remote = result.get('resource_id') if isinstance(result, dict) else None
    if not isinstance(remote, str) or not re.fullmatch(BV, remote):
        raise ValueError('missing Bilibili video ID. Check Creator Center and keep this attempt pending')
    return remote


def status(client, post, remote):
    result = client.request('GET', ROOT + 'view', params={'resource_id': remote})
    if not isinstance(result, dict) or result.get('resource_id') != remote:
        raise ValueError('the Bilibili archive ID could not be verified')
    info = result.get('addit_info')
    if not isinstance(info, dict) or type(info.get('state')) is not int:
        raise ValueError('missing Bilibili moderation state')
    mismatches = [key for key, value in metadata(post).items() if result.get(key) != value]
    outcome = 'pending'
    if mismatches:
        outcome = 'metadata-mismatch'
    elif info.get('reject_reason'):
        outcome = 'rejected'
    elif info['state'] == 0 and type(result.get('ptime')) is int and result['ptime'] > 0:
        outcome = 'published'
    return dict(status=outcome, id=remote, url='https://www.bilibili.com/video/' + remote,
                state=info['state'], detail=info.get('state_desc'), reason=info.get('reject_reason'),
                mismatches=mismatches)
