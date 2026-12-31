"""Bilibili Open Platform web OAuth and signed v2 requests. Keep tokens outside staging."""
import argparse
from contextlib import closing
from getpass import GetPassWarning, getpass
import hashlib
import hmac
from http.client import HTTPSConnection, HTTPException
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import time
from urllib.parse import parse_qs, urlencode, urlsplit
import warnings


ACCOUNT = '/arcopen/fn/user/account/info'
ARCHIVE = '/arcopen/fn/archive/'
ROUTES = {
    'GET': {ACCOUNT, ARCHIVE + 'type/list', ARCHIVE + 'view'},
    'POST': {ARCHIVE + name for name in ('video/init', 'video/complete', 'cover/upload', 'add-by-utoken')},
}
LIMIT = 4 * 1024 * 1024


def _value(value):
    if not isinstance(value, str) or not re.fullmatch(r'[!-~]{1,4096}', value):
        raise ValueError('missing or invalid Bilibili credential or authorization parameter')
    return value


def _send(host, method, target, headers, body):
    # Only report numeric error codes. Query strings, responses and exception details can carry secrets.
    try:
        with closing(HTTPSConnection(host, timeout=120)) as conn:
            conn.request(method, target, body=body, headers=headers)
            reply = conn.getresponse()
            if reply.status != 200:
                raise ValueError(f'Bilibili returned HTTP {reply.status}')
            raw = reply.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError('oversized Bilibili response')
            result = json.loads(raw.decode('utf-8'))
    except (HTTPException, OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError('Bilibili connection failed or response unreadable') from None
    if not isinstance(result, dict) or type(result.get('code')) is not int:
        raise ValueError('invalid Bilibili response')
    if result['code'] != 0:
        raise ValueError(f"Bilibili error {result['code']}")
    return result.get('data')


def _token_path():
    path = Path(os.environ.get('BILIBILI_TOKEN_FILE', ''))
    if not path.is_absolute() or path.is_symlink() or not path.parent.is_dir():
        raise ValueError('set BILIBILI_TOKEN_FILE to an absolute private file in an existing directory')
    return path


def _read_tokens(path, client_id):
    try:
        if os.name == 'posix' and path.stat().st_mode & 0o077:
            raise ValueError('insecure permissions')
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('client_id') != client_id:
            raise ValueError('wrong application')
        return data
    except (OSError, ValueError):
        raise ValueError('check the private Bilibili token file, its permissions and client ID') from None


def _credentials():
    return _value(os.getenv('BILIBILI_CLIENT_ID')), _value(os.getenv('BILIBILI_CLIENT_SECRET'))


class Client:
    def __init__(self, client_id, secret, access_token):
        self.client_id = _value(client_id)
        self._secret = _value(secret).encode()
        self._token = _value(access_token)

    @classmethod
    def from_env(cls):
        client_id, secret = _credentials()
        token = os.getenv('BILIBILI_ACCESS_TOKEN')
        if os.getenv('BILIBILI_TOKEN_FILE'):
            if token:
                raise ValueError('choose one Bilibili access token source')
            data = _read_tokens(_token_path(), client_id)
            if type(data.get('expires_in')) is not int or data['expires_in'] <= time.time():
                raise ValueError('Bilibili authorization expired. Authorize again with a new private token file')
            token = data.get('access_token')
        return cls(client_id, secret, token)

    def request(self, method, path, *, params=None, body=None, content_type='application/json'):
        if path not in ROUTES.get(method, ()) or (body is not None and not isinstance(body, bytes)):
            raise ValueError('unsupported Bilibili route or body')
        if method == 'GET' and body:
            raise ValueError('unexpected Bilibili GET body')
        if path == ARCHIVE + 'cover/upload':
            if not content_type.startswith('multipart/form-data;') or not body:
                raise ValueError('expected a multipart cover')
            signed_body = b''  # The signature excludes file data. This form has no other fields.
        elif content_type == 'application/json':
            signed_body = body or b''
        else:
            raise ValueError('unsupported Bilibili content type')
        headers = {
            'x-bili-accesskeyid': self.client_id,
            'x-bili-content-md5': hashlib.md5(signed_body, usedforsecurity=False).hexdigest(),
            'x-bili-signature-method': 'HMAC-SHA256',
            'x-bili-signature-nonce': secrets.token_hex(16),
            'x-bili-signature-version': '2.0',
            'x-bili-timestamp': str(int(time.time())),
        }
        canonical = '\n'.join(f'{k}:{headers[k]}' for k in sorted(headers))
        headers.update({'Authorization': hmac.digest(self._secret, canonical.encode(), 'sha256').hex(),
                        'Access-Token': self._token, 'Accept': 'application/json', 'Content-Type': content_type})
        target = path + ('?' + urlencode(params) if params else '')
        return _send('member.bilibili.com', method, target, headers, body)

    def account(self):
        data = self.request('GET', ACCOUNT)
        if not isinstance(data, dict) or not isinstance(data.get('openid'), str) or not re.fullmatch(
                r'[A-Za-z0-9_-]{1,128}', data['openid']):
            raise ValueError('no valid Bilibili openid returned')
        return data['openid']

    def verify(self, account):
        if self.account() != account:
            raise ValueError('signed-in Bilibili openid differs from the approved account')


def _authorization_code(client_id):
    callback = _value(os.getenv('BILIBILI_REDIRECT_URI'))
    uri = urlsplit(callback)
    if (uri.scheme != 'https' or not uri.hostname or uri.username is not None or '?' in callback
            or '#' in callback or '\\' in callback):
        raise ValueError('use a registered HTTPS callback without query parameters or fragment')
    state = secrets.token_urlsafe(32)
    query = urlencode({'client_id': client_id, 'gourl': callback, 'state': state})
    print('Review and authorize privately at https://account.bilibili.com/pc/account-pc/auth/oauth?' + query)
    with warnings.catch_warnings():
        # A redirected terminal can otherwise echo a one-time code into logs.
        warnings.simplefilter('error', GetPassWarning)
        try:
            result = getpass('Paste the full redirected URL here (hidden): ')
        except GetPassWarning:
            raise ValueError('use a private interactive terminal that supports hidden input') from None
    if not result.startswith(callback + '?') or '#' in result:
        raise ValueError('unexpected OAuth redirect')
    params = parse_qs(result[len(callback) + 1:], keep_blank_values=True)
    if params.get('state') != [state] or len(params.get('code', [])) != 1 or 'error' in params:
        raise ValueError('authorization declined or unexpected OAuth state or code')
    return _value(params['code'][0])


def authorize(refresh=False):
    """Use a single operator. A refresh token is consumed once, so never replay a failed exchange."""
    client_id, secret = _credentials()
    path = _token_path()
    if os.getenv('BILIBILI_ACCESS_TOKEN'):
        raise ValueError('unset BILIBILI_ACCESS_TOKEN before using a token file')
    form = {'client_id': client_id, 'client_secret': secret}
    if refresh:
        old = _read_tokens(path, client_id)
        form.update(grant_type='refresh_token', refresh_token=_value(old.get('refresh_token')))
        action = 'refresh_token'
    else:
        if path.exists():
            raise ValueError('choose a new private token file for authorization')
        form.update(grant_type='authorization_code', code=_authorization_code(client_id))
        action = 'token'
    # Prepare the destination before spending a single-use code or refresh token.
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', encoding='utf-8', delete=False) as stream:
        tmp = Path(stream.name)
        try:
            # Both OAuth POST routes specify URL parameters and an empty body.
            target = '/x/account-oauth2/v1/' + action + '?' + urlencode(form)
            data = _send('api.bilibili.com', 'POST', target,
                         {'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded'},
                         None)
            if not isinstance(data, dict) or type(data.get('expires_in')) is not int:
                raise ValueError('invalid Bilibili OAuth response')
            json.dump({'client_id': client_id, 'access_token': _value(data.get('access_token')),
                       'refresh_token': _value(data.get('refresh_token')), 'expires_in': data['expires_in']}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    tmp.replace(path)
    print('Bilibili authorization saved privately. Check the account before upload.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('authorize', 'refresh', 'account'))
    args = parser.parse_args()
    try:
        if args.action == 'account':
            print(json.dumps({'openid': Client.from_env().account()}))
        else:
            authorize(args.action == 'refresh')
    except (OSError, EOFError):
        parser.error('check the private token directory and interactive terminal')
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
