"""YouTube Data API v3 for a single approved upload. No automatic retries."""
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

HOST = 'www.googleapis.com'
VIDEOS = '/upload/youtube/v3/videos'


def _request(method, path, token, body=None, headers=None):
    # Never follow redirects or include response text, session URLs or credentials in errors.
    try:
        with closing(HTTPSConnection(HOST, timeout=120, blocksize=256 * 1024)) as conn:
            conn.request(method, path, body=body, headers={
                'Authorization': 'Bearer ' + token, **(headers or {})})
            response = conn.getresponse()
            expected = (200, 201) if method == 'PUT' else (200,)
            if response.status not in expected:
                raise ValueError(f'YouTube {method} returned HTTP {response.status}')
            if method == 'POST':
                return response.getheader('Location', '')
            data = json.loads(response.read(1024 * 1024))
    except (HTTPException, OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError(f'YouTube {method} failed or returned an unreadable response') from None
    if not isinstance(data, dict):
        raise ValueError('invalid YouTube response')
    return data


def verify(account: str) -> str:
    token = os.environ.get('YOUTUBE_ACCESS_TOKEN', '')
    if not re.fullmatch(r'[-A-Za-z0-9._~+/]+=*', token):
        raise ValueError('supply YOUTUBE_ACCESS_TOKEN privately')
    channels = _request('GET', '/youtube/v3/channels?part=id&mine=true', token)
    items = channels.get('items')
    if (not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict)
            or not account or items[0].get('id') != account or channels.get('nextPageToken')):
        raise ValueError('the signed-in YouTube channel must match the approved channel ID')
    return token


def _session_path(location):
    try:
        url = urlsplit(location)
        if (url.scheme == 'https' and url.netloc == HOST and url.path == VIDEOS
                and not url.fragment and parse_qs(url.query).get('upload_id')
                and re.fullmatch(r'[!-~]+', location)):
            return VIDEOS + '?' + url.query
    except ValueError:
        pass
    raise ValueError('unexpected YouTube upload session URL')


def upload(post: dict, video: Path, token: str) -> str:
    """Call after verify with the same post and its verified temporary MP4."""
    metadata = {
        'snippet': {'title': post['title'], 'description': post['description'],
                    'categoryId': post['category_id'], 'tags': post['tags']},
        'status': {'privacyStatus': post['visibility'],
                   'selfDeclaredMadeForKids': post['made_for_kids'],
                   'containsSyntheticMedia': post['synthetic_media']},
    }
    notify = 'true' if post['notify_subscribers'] else 'false'
    path = VIDEOS + '?uploadType=resumable&part=snippet,status&notifySubscribers=' + notify
    with video.open('rb') as stream:
        length = str(os.fstat(stream.fileno()).st_size)
        location = _request('POST', path, token, json.dumps(metadata).encode('utf-8'), {
            'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'video/mp4',
            'X-Upload-Content-Length': length})
        response = _request('PUT', _session_path(location), token, stream, {
            'Content-Type': 'video/mp4', 'Content-Length': length})
    remote = response.get('id')
    if not isinstance(remote, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{11}', remote):
        raise ValueError('missing YouTube video ID; reconcile the upload in Studio')
    return remote
