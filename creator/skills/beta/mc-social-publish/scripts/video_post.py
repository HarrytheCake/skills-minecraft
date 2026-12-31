"""Write localized video drafts offline, then submit one independently approved destination."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from social_post import digest
import youtube_video
import bilibili_video as bili

PLATFORMS = ('youtube', 'bilibili')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(data, required, optional=()):
    require(isinstance(data, dict) and set(required) <= data.keys() <= set(required) | set(optional),
            'check required and optional fields in VIDEO.md')


def text(value):
    require(isinstance(value, str) and value.strip() == value and value and
            all(c.isprintable() or c == '\n' for c in value), 'expected clean nonempty text')
    return value


def build(platform, data, link, video, checksum):
    if isinstance(data, dict):
        data = {'visibility': 'private', **data}
    common = {'account', 'title', 'summary', 'tags', 'category_id', 'visibility'}
    youtube = platform == 'youtube'
    switches = {'made_for_kids', 'synthetic_media', 'notify_subscribers'} if youtube else {'no_reprint'}
    optional = {'highlights', 'credits'}
    if not youtube:
        optional.update(('provider', 'cover'))
    fields(data, common | switches, optional)
    native = not youtube and data.get('provider') == 'open'
    if not youtube and not native:
        require(data.get('provider', 'biliup') == 'biliup' and 'cover' not in data,
                'choose open or biliup. Only open accepts a custom cover')
    require(all(type(data[k]) is bool for k in switches), 'use true or false for publishing switches')
    title, tags = text(data['title']), data['tags']
    require('\n' not in title and len(title) <= (100 if youtube else 80), 'check title length and line breaks')
    require(isinstance(tags, list) and 1 <= len(tags) <= 10 and all(
        not re.search(r'[,\n，]', text(tag)) and len(tag) <= (50 if youtube else 20) for tag in tags),
        'supply 1 to 10 short tags without commas or line breaks')
    require(re.fullmatch(r'[1-9][0-9]{0,4}', text(data['category_id'])) and int(data['category_id']) <= 65535,
            'select a numeric category ID')
    pattern = r'UC[A-Za-z0-9_-]{22}' if youtube else r'[1-9][0-9]{0,19}'
    if native:
        pattern = r'[A-Za-z0-9_-]{1,128}'
    require(re.fullmatch(pattern, text(data['account'])), 'check the channel ID, Open Platform openid or biliup UID')
    allowed = ('private', 'unlisted', 'public') if youtube else ('public', 'private')
    require(data['visibility'] in allowed and (not native or data['visibility'] == 'public'),
            'unsupported visibility. Private Bilibili uploads require biliup')
    parts = [text(data['summary'])]
    if 'highlights' in data:
        items = data['highlights']
        require(isinstance(items, list) and items, 'highlights must be a nonempty list')
        parts.append('\n'.join('- ' + text(item) for item in items))
    if link:
        parts.append(('Download: ' if youtube else '下载：') + link)
    if 'credits' in data:
        parts.append(('Credits: ' if youtube else '鸣谢：') + text(data['credits']))
    description = '\n\n'.join(parts)
    if youtube:
        require(len(description.encode()) <= 5000 and not re.search('[<>]', title + description),
                'check YouTube description size and angle brackets')
    else:
        require(len(description) <= 2000, 'shorten the Bilibili description')
    post = {k: data[k] for k in sorted((common | switches) - {'summary'})}
    post.update(platform=platform, description=description, media=video.name, sha256=checksum, when='now')
    if not youtube:
        post['copyright'] = 1  # original work only
        if 'provider' in data:
            post['provider'] = data['provider']
        if native:
            require(data.get('cover', '') is not None, 'omit cover or supply a filename')
            bili.validate(post, video, data.get('cover'))
    key = hashlib.sha256(json.dumps(post, sort_keys=True).encode()).hexdigest()
    return dict(post=post, approval=key)


def prepare(brief):
    data = json.loads(brief.read_text(encoding='utf-8-sig'))
    fields(data, ('video',), ('release_url', *PLATFORMS))
    link = None
    if 'release_url' not in data:
        require('youtube' not in data and isinstance(data.get('bilibili'), dict)
                and data['bilibili'].get('provider') == 'open', 'include a public HTTPS release link')
    else:
        link = text(data['release_url'])
        url = urlsplit(link)
        require(url.scheme == 'https' and url.hostname and url.username is None and not url.query
                and not re.search(r'[\s\\]', link), 'supply a public HTTPS release URL without credentials or query')
    name = text(data['video'])
    video = brief.parent / name
    require(video.name == name and not re.search(r'[:\\/\n]', name) and video.suffix.lower() == '.mp4'
            and not video.is_symlink() and video.is_file() and video.stat().st_size, 'expected a local MP4 beside brief')
    checksum = digest(video)
    jobs = {p: build(p, data[p], link, video, checksum) for p in PLATFORMS if p in data}
    require(jobs, 'choose at least one destination')
    return video, jobs


def bilibili_setup(args, post):
    exe, cookies = args.biliup, args.cookies
    for path in (exe, cookies):
        require(path and path.is_absolute() and path.is_file() and not path.is_symlink()
                and not path.resolve().is_relative_to(args.brief.parent.resolve()),
                'select a trusted absolute biliup executable and login file outside staging')
    require(exe.name.lower() in ('biliup', 'biliup.exe'), 'expected the standalone biliup CLI')
    try:
        auth = json.loads(cookies.read_text(encoding='utf-8-sig'))
        ids = [str(c['value']) for c in auth['cookie_info']['cookies'] if c['name'] == 'DedeUserID']
        require(ids == [post['account']] and str(auth['token_info']['mid']) == post['account'],
                'wrong account')
    except (KeyError, TypeError, OSError, ValueError):
        raise ValueError('check the private biliup login and verified UID') from None
    privacy = ['--submit=web', '--is-only-self=1'] if post['visibility'] == 'private' else []
    return [str(exe), '--user-cookie', str(cookies), 'upload', *privacy,
            '--copyright=1', '--tid=' + post['category_id'], '--title=' + post['title'],
            '--desc=' + post['description'], '--tag=' + ','.join(post['tags']),
            '--no-reprint=' + str(int(post['no_reprint']))]


def submit_bilibili(cmd, video):
    env = os.environ.copy()
    for name in list(env):
        if name == 'YOUTUBE_ACCESS_TOKEN' or name.startswith('BILIBILI_'):
            env.pop(name)
    try:
        result = subprocess.run(cmd + [str(video)], cwd=video.parent, env=env, check=True, timeout=7200,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except (OSError, subprocess.SubprocessError):
        raise ValueError('biliup outcome unknown; check Creator Center before any further submission') from None
    # Keep the CLI logs private. A returned ID is useful for lookup, never proof of visibility.
    ids = set(re.findall(rb'\bBV[A-Za-z0-9]{10}\b', result.stdout)) if isinstance(result.stdout, bytes) else set()
    ids = {i.decode('ascii') for i in ids}
    ids -= {i for i in ids if any(i in part for part in cmd)}  # a video linked in the post itself
    return {'id': ids.pop()} if len(ids) == 1 else {}


def record(path, data):
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f)


def deliver(args, video, job):
    post, key = job['post'], job['approval']
    require(args.approve == key and args.verified_account == post['account'], 'review the current draft and account')
    native = post.get('provider') == 'open'
    check_status = getattr(args, 'action', None) == 'status'
    if native:
        require(not getattr(args, 'biliup', None) and not getattr(args, 'cookies', None),
                'the approved Open Platform route cannot use biliup or cookies')
    elif check_status:
        raise ValueError('remote status is available for Bilibili Open Platform only')
    state = args.state.resolve()
    require(not state.is_relative_to(video.parent.resolve()), 'keep private state outside staging')
    if not check_status:
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = state / (post['platform'] + '-' + post['account'] + '.pending')
    receipt = state / (key + '.json')
    accepted = state / (key + '.submitted')
    id_pattern = r'[A-Za-z0-9_-]{11}' if args.platform == 'youtube' else bili.BV
    if receipt.exists():
        data = json.loads(receipt.read_text(encoding='utf-8'))
        fields(data, ('approval', 'status', 'id'))
        require(data['approval'] == key and data['status'] == 'operator-confirmed'
                and re.fullmatch(id_pattern, text(data['id']))
                and (args.confirm_id is None or args.confirm_id == data['id']), 'check existing receipt')
        if check_status:
            return bili.status(bili.session(post['account']), post, data['id'])
        return data
    if marker.exists():
        require(json.loads(marker.read_text(encoding='utf-8')) == {'approval': key},
                'resolve earlier submission for this account before submitting an edit')
        submission = json.loads(accepted.read_text(encoding='utf-8')) if accepted.exists() else {}
        fields(submission, (), ('id',))
        if 'id' in submission:
            require(re.fullmatch(id_pattern, text(submission['id'])), 'check saved video ID')
        if check_status:
            require('id' in submission, 'no saved BV ID. Check the original attempt in Creator Center')
            return bili.status(bili.session(post['account']), post, submission['id'])
        if args.confirm_id is None:
            return dict(status='pending', **submission)
        require(re.fullmatch(id_pattern, args.confirm_id) and submission.get('id', args.confirm_id) == args.confirm_id,
                'check the independently verified video ID')
        if native:
            evidence = bili.status(bili.session(post['account']), post, args.confirm_id)
            require(evidence['status'] == 'published', 'check moderation and metadata before confirmation')
        result = dict(status='operator-confirmed', approval=key, id=args.confirm_id)
        record(receipt, result)
        marker.unlink()
        return result
    require(not check_status, 'no saved submission for this preview')
    # An empty ID is still a confirmation. It must never fall through to an upload.
    require(args.confirm_id is None and not accepted.exists(), 'no matching pending submission; reconcile state')
    youtube = args.platform == 'youtube'
    if youtube:
        require(not args.biliup and not args.cookies, 'unexpected Bilibili options')
        token = youtube_video.verify(post['account'])
    elif native:
        client = bili.session(post['account'])
    else:
        cmd = bilibili_setup(args, post)
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / 'video.mp4'
        shutil.copyfile(video, staged)
        require(digest(staged) == post['sha256'], 'video changed after preview')
        if native:
            # Before archive submission only temporary media exists. An interrupted transfer can start over.
            token, body = bili.transfer(client, post, staged, video.parent)
        record(marker, {'approval': key})
        if youtube:
            evidence = {'id': youtube_video.upload(post, staged, token)}
        elif native:
            evidence = {'id': bili.submit(client, token, body)}
        else:
            evidence = submit_bilibili(cmd, staged)
        record(accepted, evidence)
    return dict(status='pending', **evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    categories = actions.add_parser('categories', help='list Bilibili Open Platform subcategories')
    categories.add_argument('--verified-account', required=True)
    for action in ('preview', 'upload', 'confirm', 'status'):
        p = actions.add_parser(action)
        p.add_argument('brief', type=Path)
        if action == 'preview':
            p.add_argument('--out', type=Path, required=True)
            continue
        p.add_argument('--platform', choices=PLATFORMS, required=True)
        p.add_argument('--approve', required=True)
        p.add_argument('--verified-account', required=True)
        p.add_argument('--state', required=True, type=Path)
        if action == 'confirm':
            p.add_argument('--confirm-id', required=True)
        elif action == 'upload':
            p.add_argument('--biliup', type=Path)
            p.add_argument('--cookies', type=Path)
        if action != 'confirm':
            p.set_defaults(confirm_id=None)
    args = parser.parse_args()
    try:
        if args.action == 'categories':
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8')
            print(json.dumps(bili.categories(bili.session(args.verified_account)), ensure_ascii=False, indent=2))
            return
        video, jobs = prepare(args.brief)
        if args.action == 'preview':
            args.out.mkdir(parents=True, exist_ok=False)
            for platform, job in jobs.items():
                (args.out / (platform + '.json')).write_text(json.dumps(job, indent=2, ensure_ascii=False),
                                                           encoding='utf-8')
                (args.out / (platform + '.txt')).write_bytes(job['post']['description'].encode())
                print(platform, 'preview only; not uploaded. SHA256:', job['approval'])
        else:
            require(args.platform in jobs, 'destination missing from brief')
            print(json.dumps(deliver(args, video, jobs[args.platform])))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
