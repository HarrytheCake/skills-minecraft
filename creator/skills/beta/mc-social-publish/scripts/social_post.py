"""Preview a post offline, reserve an MCP handoff or submit through a trusted CLI or adapter."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def preview(job):
    post = json.loads(job.read_text(encoding='utf-8'))
    fields = {'platform', 'account', 'visibility', 'when', 'text', 'release_url'}
    if isinstance(post, dict) and 'provider' in post:
        fields.update({'provider', 'title'})
    if not isinstance(post, dict) or set(post) != fields | {'media'}:
        raise ValueError('expected ' + ', '.join(sorted(fields)) + ' and media only')
    if not all(isinstance(post[k], str) and post[k].strip() for k in fields):
        raise ValueError('post fields must be nonempty strings')
    if post['when'] != 'now':
        when = post['when']
        time = datetime.fromisoformat(when[:-1] + '+00:00' if when.endswith('Z') else when)
        if time.tzinfo is None:
            raise ValueError('include a time zone for scheduled delivery')
    url = urlsplit(post['release_url'])
    if url.scheme != 'https' or not url.hostname or url.username is not None or url.query:
        raise ValueError('use a public HTTPS release link without credentials or query parameters')
    if not isinstance(post['media'], list):
        raise ValueError('media must be an array of file names')
    if 'provider' in post:
        if post['provider'] not in ('aitoearn-cn', 'aitoearn-global', 'sau'):
            raise ValueError('choose aitoearn-cn, aitoearn-global or sau')
        if len(post['media']) != 1 or not str(post['media'][0]).lower().endswith('.mp4'):
            raise ValueError('provider jobs require exactly one MP4')
        if post['provider'] == 'sau':
            if post['platform'] not in ('douyin', 'xiaohongshu', 'kuaishou', 'youtube'):
                raise ValueError('unsupported sau platform')
            if post['visibility'] != 'public' or post['when'] != 'now':
                raise ValueError('sau only supports approved public, immediate jobs here')
            if not re.fullmatch(r'[\w-]{1,64}', post['account']):
                raise ValueError('use a simple local sau account alias')
    media = []
    for name in post['media']:
        if (not isinstance(name, str) or not name or Path(name).name != name or ':' in name or '\\' in name
                or Path(name).suffix.lower() not in {'.mp4', '.webm', '.png', '.jpg', '.jpeg', '.srt'}):
            raise ValueError('expected a local video, caption or image filename beside the job')
        path = job.parent / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('media must be regular, local files')
        media.append({'name': name, 'sha256': digest(path)})
    post['media'] = media
    key = hashlib.sha256(json.dumps(post, sort_keys=True).encode()).hexdigest()
    return post, key


def adapter_call(adapter, request):
    try:
        result = subprocess.run([sys.executable, '-I', str(adapter)], input=json.dumps(request).encode(),
                                capture_output=True, timeout=600, check=True)
        reply = json.loads(result.stdout)
    except (subprocess.SubprocessError, OSError, ValueError):
        raise ValueError('adapter failed; check account, credentials and remote status before retrying') from None
    if not isinstance(reply, dict):
        raise ValueError('invalid adapter response')
    return reply


def stage_media(job, post, directory):
    for item in post['media']:
        path = directory / item['name']
        shutil.copyfile(job.parent / item['name'], path)
        if digest(path) != item['sha256']:
            raise ValueError('media changed after approval')


def sau_call(executable, args):
    try:
        subprocess.run([str(executable), *args], check=True, timeout=900, cwd=executable.parent,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        raise ValueError(f'sau {args[1]} failed; check the account and any pending delivery privately') from None


def provider_delivery(job, post, key, args):
    state = args.state
    pending = state / (key + '.pending')
    receipt = state / (key + '.json')
    if receipt.exists():
        return json.loads(receipt.read_text(encoding='utf-8'))
    if args.confirmed:
        status, remote = args.confirmed
        if (not pending.is_file() or status not in ('scheduled', 'published')
                or (status == 'scheduled' and post['when'] == 'now')
                or not re.fullmatch(r'[\w.-]{1,200}', remote)):
            raise ValueError('expected a pending job and independently confirmed status and post ID')
        record = dict(key=key, status=status, id=remote, evidence='operator-confirmed')
        with receipt.open('x', encoding='utf-8') as stream:
            json.dump(record, stream)
        return record
    if pending.exists():
        return dict(key=key, status='pending', action='check remote status only; do not upload again')
    if args.verified_account != post['account']:
        raise ValueError('verify the selected account independently before starting delivery')
    if post['provider'] == 'sau':
        exe = args.sau
        if (not exe or not exe.is_absolute() or not exe.is_file() or exe.name.lower() not in ('sau', 'sau.exe')
                or exe.resolve().is_relative_to(job.parent.resolve())):
            raise ValueError('supply a trusted absolute sau executable outside staging')
        account = '--account=' + post['account']
        sau_call(exe, [post['platform'], 'check', account])
        with tempfile.TemporaryDirectory() as tmp:
            stage_media(job, post, Path(tmp))
            video = Path(tmp) / post['media'][0]['name']
            command = [post['platform'], 'upload-video', account, '--file=' + str(video),
                       '--title=' + post['title'], '--desc=' + post['text'] + '\n\n' + post['release_url']]
            if post['platform'] == 'youtube':
                command.append('--visibility=public')
            state.mkdir(parents=True, exist_ok=True)
            pending.touch(exist_ok=False)
            sau_call(exe, command)
        return dict(key=key, status='pending', action='verify in the platform dashboard')
    if not args.handoff:
        raise ValueError('AiToEarn requires --handoff to the authorized MCP client')
    state.mkdir(parents=True, exist_ok=True)
    pending.touch(exist_ok=False)
    return dict(key=key, status='reserved', action='one MCP handoff; not uploaded', post=post)


def deliver(job, post, key, approved, state, adapter):
    if approved != key:
        raise ValueError('approval does not match this post; review the preview again')
    if (not adapter.is_absolute() or not adapter.is_file() or adapter.suffix != '.py'
            or adapter.resolve().is_relative_to(job.parent.resolve())):
        raise ValueError('select a trusted adapter outside staging by absolute Python file path')
    pending = state / (key + '.pending')
    receipt = state / (key + '.json')
    if receipt.exists():
        return json.loads(receipt.read_text(encoding='utf-8'))
    request = {'key': key, 'post': post}
    account = adapter_call(adapter, dict(request, action='check'))
    if account != {'platform': post['platform'], 'account': post['account'], 'ready': True}:
        raise ValueError('adapter is not ready for the approved destination')
    state.mkdir(parents=True, exist_ok=True)
    if not pending.exists():
        with tempfile.TemporaryDirectory() as tmp:
            stage_media(job, post, Path(tmp))
            # The exclusive marker outlives a timeout: subsequent runs only query status.
            pending.touch(exist_ok=False)
            adapter_call(adapter, dict(request, action='publish', media_dir=tmp))
    result = adapter_call(adapter, dict(request, action='status'))
    expected = {'published'} if post['when'] == 'now' else {'scheduled', 'published'}
    remote = result.get('id')
    if (result.get('key') != key or result.get('status') not in expected
            or not isinstance(remote, str) or not remote.strip()):
        raise ValueError('unconfirmed delivery; rerun to check status only, not to repost')
    record = {'key': key, 'id': remote, 'status': result['status']}
    with receipt.open('x', encoding='utf-8') as stream:
        json.dump(record, stream)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--approve', metavar='SHA256')
    parser.add_argument('--state', type=Path, help='persistent private receipt directory')
    parser.add_argument('--verified-account', help='independently verified provider account or alias')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--adapter', type=Path, help='absolute path to an independently trusted Python adapter')
    action.add_argument('--sau', type=Path, help='absolute path to an installed sau executable')
    action.add_argument('--handoff', action='store_true', help='reserve one AiToEarn MCP submission')
    action.add_argument('--confirmed', nargs=2, metavar=('STATUS', 'ID'), help='record independently verified publication')
    args = parser.parse_args()
    try:
        post, key = preview(args.job)
        if args.approve is None:
            print(json.dumps(post, ensure_ascii=False, indent=2))
            print('Preview only. SHA256:', key)
            return
        if args.approve != key or not args.state:
            parser.error('delivery requires the current approval digest and --state')
        if 'provider' in post:
            if args.adapter:
                parser.error('provider jobs cannot switch to a custom adapter')
            result = provider_delivery(args.job, post, key, args)
        else:
            if not args.adapter:
                parser.error('custom delivery requires --adapter')
            result = deliver(args.job, post, key, args.approve, args.state, args.adapter)
        print(json.dumps(result))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
