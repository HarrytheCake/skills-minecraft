"""Compare two evaluator-curated records. See COMPARE.md for the input contract."""
from itertools import zip_longest
import json
from pathlib import Path
import sys


BUCKETS = ('uncached_input', 'cache_read', 'cache_write', 'output')
MEASURES = ('wall_ms', 'setup_ms', 'build_ms', 'human_ms', 'interventions',
            'approvals', 'failed_attempts', 'retries', 'skipped_checks',
            'tool_bytes', 'download_bytes')


MATCH = set('task rubric agent model settings machine tools permissions cache limits'.split())
STATUS = ('passed', 'failed', 'blocked', 'not_reached')


def require(condition):
    if not condition:
        raise ValueError


def unique_object(items):
    obj = dict(items)
    require(len(obj) == len(items))
    return obj


def measurement(value):
    require(value is None or (type(value) is int and 0 <= value < 2**63))


def load(path, arms):
    data = json.loads(Path(path).read_text('utf-8'), object_pairs_hook=unique_object)
    require(isinstance(data, dict) and not data.keys() - {
        'arm', 'match', 'isolation', 'quality', 'first_input', 'stages'})
    require(data['arm'] in arms and data['quality'] in STATUS)
    require(data['isolation'] in ('clean', 'contaminated', 'unreviewed'))
    measurement(data.get('first_input'))
    match = data['match']
    require(isinstance(match, dict) and match.keys() == MATCH)
    require(all(isinstance(v, str) and v.strip() for v in match.values()))
    require(isinstance(data['stages'], list) and data['stages'])
    seen = set()
    for stage in data['stages']:
        require(isinstance(stage, dict) and not stage.keys() - {'id', 'gate', 'calls', *MEASURES})
        name = stage['id']
        require(isinstance(name, str) and name.strip() and name not in seen)
        seen.add(name)
        require(stage['gate'] in STATUS and 'wall_ms' in stage)
        for key in MEASURES:
            measurement(stage.get(key))
        if stage['wall_ms'] is not None:
            for wait in ('setup_ms', 'build_ms', 'human_ms'):
                require(stage.get(wait) is None or stage[wait] <= stage['wall_ms'])
        calls = stage['calls']
        if calls is not None:
            require(isinstance(calls, list))
            for call in calls:
                require(isinstance(call, list) and len(call) == len(BUCKETS))
                for count in call:
                    measurement(count)
    return data


def total(values):
    return None if None in values else sum(values)


def stage_summary(stage):
    result = {key: stage.get(key) for key in MEASURES}
    for i, key in enumerate(BUCKETS):
        calls = stage['calls']
        result[key] = None if calls is None else total([call[i] for call in calls])
    result['tokens'] = total([result[key] for key in BUCKETS])
    result['gate'] = stage['gate']
    return result


def summarize(arm):
    stages = [stage_summary(stage) for stage in arm['stages']]
    overall = {key: total([s[key] for s in stages]) for key in MEASURES + BUCKETS + ('tokens',)}
    passed = (arm['quality'] == 'passed' and overall['interventions'] == 0
              and all(s['gate'] == 'passed' for s in stages))
    overall.update(completion=int(passed), quality=arm['quality'], isolation=arm['isolation'])
    return stages, overall


def pair(left, right, eligible):
    result = {'baseline': left, 'profile': right}
    for key, name in [('tokens', 'token_savings_pct'), ('wall_ms', 'time_savings_pct')]:
        result[name] = None
        if eligible and left[key] and right[key] is not None:
            result[name] = 100 * (left[key] - right[key]) / left[key]
    return result


def compare(base, profile):
    left, a = summarize(base)
    right, b = summarize(profile)
    same_stages = [s['id'] for s in base['stages']] == [s['id'] for s in profile['stages']]
    eligible = (same_stages and base['match'] == profile['match'] and
                all(row['completion'] and row['isolation'] == 'clean' and row['skipped_checks'] == 0
                    for row in (a, b)))
    delta = None
    if eligible and base.get('first_input') is not None and profile.get('first_input') is not None:
        delta = profile['first_input'] - base['first_input']
    return {'scope': 'pilot', 'profile': profile['arm'], 'first_input_delta': delta,
            'verdict': 'matched' if eligible else 'completion_only',
            'overall': pair(a, b, eligible),
            'stages': [pair(x, y, eligible) for x, y in zip_longest(left, right)]}


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 3)
        baseline = load(sys.argv[1], ('baseline',))
        profile = load(sys.argv[2], ('lite', 'full'))
    except (ValueError, KeyError, OSError, RecursionError):
        print('invalid record', file=sys.stderr)
        sys.exit(2)
    print(json.dumps(compare(baseline, profile), allow_nan=False))
