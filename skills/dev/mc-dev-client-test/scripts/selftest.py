"""Bind an opt-in in-game self-test to one attempt. Never starts Minecraft or reads player logs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets


def digest(path):
    if not path:
        return None
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        raise ValueError('expected a nonempty regular file')
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(block)
    return sha.hexdigest()


def validate(plan):
    if not re.fullmatch('[0-9a-f]{32}', plan['run']) or plan['side'] not in ('client', 'server'):
        raise ValueError('invalid attempt or side')
    checks = plan['checks']
    if (not isinstance(checks, list) or not 1 <= len(checks) <= 128 or len(set(checks)) != len(checks)
            or not all(re.fullmatch(r'[a-z][a-z0-9_-]{0,63}', name) for name in checks)):
        raise ValueError('use distinct lowercase check names')
    if plan['jar_sha256'] and plan['jar_sha256'] == plan['host_sha256']:
        raise ValueError('host and add-on jars must differ')


def begin(args):
    plan = dict(run=secrets.token_hex(16), side=args.side, checks=args.checks,
                jar_sha256=digest(args.jar), host_sha256=digest(args.host))
    validate(plan)
    with args.plan.open('x', encoding='utf-8') as stream:
        json.dump(plan, stream, indent=2)
    return dict(run=plan['run'], status='awaiting-game')


def verify(args):
    if args.exit_code != 0:
        raise ValueError('runner did not exit successfully')
    plan = json.loads(args.plan.read_bytes())
    validate(plan)
    if digest(args.jar) != plan['jar_sha256'] or digest(args.host) != plan['host_sha256']:
        raise ValueError('tested artifacts missing or changed; start a new attempt')
    if not args.results.is_file() or args.results.is_symlink() or args.results.stat().st_size > 65536:
        raise ValueError('expected a small dedicated self-test result file')
    data = args.results.read_bytes()
    lines = data.decode('utf-8').splitlines()
    prefix = f"MC_TEST {plan['run']} {plan['side']} "
    expected = {prefix + name + ' PASS' for name in plan['checks']}
    n = len(expected)
    if len(lines) != n + 1 or lines[-1] != prefix + f'{n}/{n} PASS' or set(lines[:-1]) != expected:
        raise ValueError('wrong run, side, failed, missing, duplicate or unexpected test result')
    return dict(plan, status='selftest-match', results_sha256=hashlib.sha256(data).hexdigest(),
                scope='installed-jar' if args.jar else 'dev-classpath')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    start = commands.add_parser('begin')
    start.add_argument('--side', required=True, choices=['client', 'server'])
    start.add_argument('--checks', nargs='+', required=True)
    finish = commands.add_parser('verify')
    finish.add_argument('--exit-code', required=True, type=int)
    finish.add_argument('--results', required=True, type=Path)
    for command in (start, finish):
        command.add_argument('plan', type=Path)
        command.add_argument('--host', type=Path, help='installed host mod jar')
        command.add_argument('--jar', type=Path, help='installed runtime jar only, omit for dev classpaths')
    args = parser.parse_args()
    try:
        print(json.dumps(begin(args) if args.action == 'begin' else verify(args)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
