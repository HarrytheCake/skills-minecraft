"""Check only the editor's local, read-only editor_context method. No workspace changes."""
import http.client
import json
import os
import re
import sys
import uuid


def check(url, token):
    match = re.fullmatch(r'(https?)://127\.0\.0\.1(?::([0-9]{1,5}))?/?', url)
    if not match or not 1 <= int(match[2] or 80) <= 65535:
        raise ValueError('expected the editor loopback URL')
    if not re.fullmatch(r'[!-~]{1,8192}', token):
        raise ValueError('missing or invalid editor token')
    transport = http.client.HTTPSConnection if match[1] == 'https' else http.client.HTTPConnection
    request_id = str(uuid.uuid4())
    body = json.dumps(dict(version=1, requestId=request_id, method='editor_context', params={}))
    # An editor token must never follow a proxy setting or a redirect.
    conn = transport('127.0.0.1', int(match[2]) if match[2] else None, timeout=5)
    try:
        conn.request('POST', '/v1/call', body, {'Content-Type': 'application/json',
                                               'Authorization': 'Bearer ' + token})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError('editor HTTP error')
        data = json.loads(response.read(1024 * 1024))
    finally:
        conn.close()
    if (not isinstance(data, dict) or data.get('version') != 1 or data.get('requestId') != request_id
            or data.get('ok') is not True or not isinstance(data.get('result'), dict)):
        raise ValueError('unexpected editor response')
    info = data['result']
    methods = info.get('methods')
    if (info.get('host') not in ('electron', 'aui') or not isinstance(methods, list)
            or not all(isinstance(name, str) for name in methods)):
        raise ValueError('unrecognized editor host')
    required = {'script_open', 'script_read', 'script_edit', 'object_edit', 'script_save'}
    return info['host'], sorted(required.difference(methods))


if __name__ == '__main__':
    try:
        host, missing = check(os.getenv('IC_EDITOR_URL', ''), os.getenv('IC_EDITOR_TOKEN', ''))
    except (OSError, ValueError, http.client.HTTPException):
        sys.exit('Editor check failed. Check the active bridge, IC_EDITOR_URL and IC_EDITOR_TOKEN privately.')
    print(f'PASS: editor bridge ({host})')
    if missing:
        print('Not advertised:', ', '.join(missing))
