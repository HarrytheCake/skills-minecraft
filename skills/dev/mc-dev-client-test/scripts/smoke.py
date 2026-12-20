"""Preview or run a reviewed foreground dev client with the self-test protocol."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

sys.dont_write_bytecode = True  # preview must not create a sibling cache
sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling under python -I
import selftest


def reserve():
    slots = Path.home() / '.mc-dev-client-test'
    slots.mkdir(mode=0o700, exist_ok=True)
    for number in (1, 2):
        slot = slots / f'slot-{number}'
        try:
            slot.mkdir(mode=0o700)
        except FileExistsError:
            continue
        return slot
    raise ValueError('both client slots reserved; check owners before stale recovery')


def attempt(args, command):
    if os.name == 'posix':
        # Inherited SIG_IGN auto-reaps children; subprocess can mistake ECHILD for exit 0.
        signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    slot = reserve()
    owner = slot / 'owner.txt'
    uncertain = False
    try:
        game, env, original = prepare(args)
        with owner.open('x', encoding='ascii') as record, (args.out / 'client.log').open('xb') as log:
            print('runner', os.getpid(), file=record, flush=True)
            uncertain = True
            try:
                child = subprocess.Popen(command, cwd=game, env=env, stdin=subprocess.DEVNULL,
                                         stdout=log, stderr=subprocess.STDOUT)
            except OSError:
                uncertain = False
                raise
            try:
                print('child', child.pid, file=record, flush=True)
                args.exit_code = child.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                raise ValueError('client timeout') from None
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=5)
                uncertain = False
        if args.exit_code != 0:
            raise ValueError(f'client exited with status {args.exit_code}')
        if selftest.digest(args.plan) != original:
            raise ValueError('attempt plan changed')
        return selftest.verify(args)
    finally:
        if not uncertain:
            owner.unlink(missing_ok=True)
            slot.rmdir()


def prepare(args):
    args.out.mkdir(mode=0o700)
    game = args.out / 'game'
    game.mkdir()
    args.plan = args.out / 'plan.json'
    args.results = args.out / 'results.txt'
    args.side, args.jar, args.host = 'client', None, None
    run = selftest.begin(args)['run']
    original = selftest.digest(args.plan)
    env = dict(os.environ, MC_TEST_RUN=run, MC_TEST_SIDE='client',
               MC_TEST_GAME_DIR=str(game), MC_TEST_RESULTS=str(args.results))
    return game, env, original


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--checks', nargs='+', required=True)
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--run', action='store_true')
    argv = sys.argv[1:]
    if '--' not in argv:
        parser.error('expected -- followed by the foreground executable and arguments')
    split = argv.index('--')
    args = parser.parse_args(argv[:split])
    command = argv[split + 1:]
    if not command or not 1 <= args.timeout <= 3600:
        parser.error('supply a command and a timeout of 1 to 3600 seconds')
    try:
        exe = Path(command[0])
        if not exe.is_absolute() or not exe.is_file() or not os.access(exe, os.X_OK):
            parser.error('expected an absolute executable')
        shells = {'sh', 'bash', 'dash', 'fish', 'ksh', 'zsh', 'cmd', 'powershell', 'pwsh'}
        for path in (exe, exe.resolve(strict=True)):
            if (path.stem.lower() in shells or path.suffix.lower() in ('.bat', '.cmd')
                    or (os.name == 'nt' and path.suffix.lower() != '.exe')):
                parser.error('use a foreground executable, not a shell or batch file')
        if os.path.lexists(args.out) or not args.out.parent.is_dir():
            parser.error('choose a new folder under an existing private directory')
        args.out = args.out.resolve()
        selftest.validate(dict(run='0' * 32, side='client', checks=args.checks,
                               jar_sha256=None, host_sha256=None))
        if args.run:
            print(json.dumps(attempt(args, command)))
        else:
            print(json.dumps(dict(status='preview', checks=args.checks, timeout=args.timeout)))
    except subprocess.TimeoutExpired:
        parser.error('child exit unconfirmed; slot retained for manual inspection')
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
