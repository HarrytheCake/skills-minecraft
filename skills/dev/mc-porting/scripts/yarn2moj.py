"""Report possible Yarn member strings in Java Mixin annotations, without edits."""
import argparse
import os
from collections import defaultdict
from pathlib import Path
import re


CLASS = r'[\w$]+(?:/[\w$]+)*'
TYPE = rf'\[*(?:[BCDFIJSZ]|L{CLASS};)'
METHOD = rf'\((?:{TYPE})*\)(?:V|{TYPE})'
SELECTOR = re.compile(rf'(?:L({CLASS});)?([\w$]+|<init>)({METHOD}|:{TYPE})?')
OBJECT = re.compile(r'L([^;]+);')


class Mappings:
    def __init__(self, path, source, target):
        with path.open(encoding='utf-8-sig') as stream:
            header = stream.readline().rstrip('\r\n').split('\t')
            columns = header[3:]
            if (header[:3] != ['tiny', '2', '0'] or source == target or
                    len(set(columns)) != len(columns) or not all(columns) or
                    source not in columns or target not in columns):
                raise ValueError('expected Tiny v2.0 with distinct --from and --to columns')
            left, right = columns.index(source), columns.index(target)
            self.classes = {}
            self.alias = {}
            self.members = defaultdict(set)
            owner = None
            for line, row in enumerate(stream, 2):
                fields = row.rstrip('\r\n').split('\t')
                if fields[0] == 'c' and len(fields) == len(columns) + 1:
                    names = fields[1:]
                    owner = names[0]
                    if not owner or owner in self.classes or any(
                            n and not re.fullmatch(CLASS, n) for n in names):
                        raise ValueError(f'invalid or duplicate class at line {line}')
                    self.classes[owner] = names[right]
                    raw_members = {}  # each owner has exactly one class block
                    for name in filter(None, (names[left], names[right])):
                        if self.alias.setdefault(name, owner) != owner:
                            raise ValueError(f'conflicting class at line {line}')
                elif fields[:2] in (['', 'm'], ['', 'f']):
                    method = fields[1] == 'm'
                    names = fields[3:]
                    if (not owner or len(names) != len(columns) or not names[0] or
                            not re.fullmatch(METHOD if method else TYPE, fields[2])):
                        raise ValueError(f'invalid member at line {line}')
                    key = method, names[0], fields[2]
                    if raw_members.setdefault(key, names) != names:
                        raise ValueError(f'conflicting member at line {line}')
                    old, new = names[left], names[right]
                    for name in {old, new} - {''}:
                        self.members[owner, method, name].add((fields[2], old, new, names[0]))
                elif fields[0] or fields[1:2] == ['escaped-names'] or (
                        owner and len(fields) > 1 and fields[1] not in ('', 'c')):
                    raise ValueError(f'unsupported mapping at line {line}')
            if not self.classes:
                raise ValueError('no mapped classes')

    def check(self, text, context, kind, at):
        match = SELECTOR.fullmatch(text)
        if not match:
            return 'manual review: unsupported selector'
        explicit, name, desc = match.groups()
        method = kind != 'Accessor'
        if kind == 'At':
            if not explicit or not desc or at not in ('"INVOKE"', '"FIELD"'):
                return 'manual review: expected qualified INVOKE or FIELD target'
            method = at == '"INVOKE"'
        elif kind in ('Accessor', 'Invoker') and (explicit or desc):
            return 'manual review: expected simple member name'
        if desc and method != desc.startswith('('):
            return 'manual review: wrong descriptor kind'
        owner = self.alias.get(explicit or context)
        if not owner or not self.classes[owner].startswith('net/minecraft/'):
            return 'manual review: unknown or external owner'
        if explicit and kind != 'At' and owner != self.alias.get(context):
            return 'manual review: owner does not match a resolved mixin target'
        if desc:
            # Compare in namespace zero, even for a partly migrated descriptor.
            desc = OBJECT.sub(lambda m: 'L' + self.alias.get(m[1], m[1]) + ';', desc.lstrip(':'))
        rows = [row for row in self.members[owner, method, name] if not desc or row[0] == desc]
        if len(rows) != 1:
            return 'manual review: ambiguous or unknown member'
        raw, _, new, _ = rows[0]
        if not new or any(not self.classes.get(c, c) for c in OBJECT.findall(raw)):
            return 'manual review: incomplete target mapping'
        targets = [r for r in self.members[owner, method, new] if r[2] == new and (not desc or r[0] == raw)]
        if len(targets) != 1:
            return 'manual review: ambiguous target'
        result = (f'L{self.classes[owner]};' if explicit else '') + new
        if desc:
            result += ('' if method else ':') + OBJECT.sub(
                lambda m: 'L' + self.classes.get(m[1], m[1]) + ';', raw)
        if result != text:
            return 'candidate ' + result


TOKEN = re.compile(r'''//[^\n]*|/\*[\s\S]*?\*/|
                       """(?:\\[\s\S]|[^"\\]|"(?!""))*"""|
                       "(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|[\w$]+|\S''', re.X)


def scan(source, mappings):
    tokens = [m for m in TOKEN.finditer(source) if not m[0].startswith(('//', '/*'))]
    if any(m[0] in ('"', "'") or (m[0] == '/' and source.startswith('/*', m.start()))
           for m in tokens):
        raise ValueError('unterminated Java comment or literal')
    words = [m[0] for m in tokens]
    pairs = {}
    stack = []
    for i, word in enumerate(words):
        if word in ('(', '{'):
            stack.append(i)
        elif word in (')', '}'):
            if not stack or words[stack[-1]] != {')': '(', '}': '{'}[word]:
                raise ValueError('unbalanced Java delimiters')
            pairs[stack.pop()] = i
    if stack:
        raise ValueError('unbalanced Java delimiters')

    def split(start, end):
        i = start
        while i < end:
            if words[i] == ',':
                yield start, i
                start = i + 1
            i = pairs.get(i, i) + 1
        if start < end:
            yield start, end

    annotations = []
    disabled_until = -1
    disabled_mixin = False
    imports = defaultdict(set)
    for i, word in enumerate(words):
        if word == 'import':
            end = words.index(';', i)
            imports[words[end-1]].add(''.join(words[i+1:end]).replace('.', '/'))
        if word != '@':
            continue
        j = i + 1
        while words[j+1:j+2] == ['.']:
            j += 2
        if words[j+1:j+2] != ['(']:
            continue
        args = {}
        for a, b in split(j+2, pairs[j+1]):
            if words[a+1:a+2] == ['=']:
                args[words[a]] = (a+2, b)
            else:
                args['value'] = (a, b)
            if a == b or a+2 == b and words[a+1] == '=':
                raise ValueError('empty annotation argument')
        if 'remap' in args:
            a, b = args['remap']
            if words[a:b] != ['true']:
                disabled_until = max(disabled_until, pairs[j+1])
                disabled_mixin |= words[j] == 'Mixin'
        annotations.append((words[j], args, i < disabled_until))

    context = None
    mixins = [args for kind, args, _ in annotations if kind == 'Mixin']
    if len(mixins) == 1 and 'targets' not in mixins[0]:
        a, b = mixins[0].get('value', (0, 0))
        value = ''.join(words[a:b])
        if value.endswith('.class'):
            name = value[:-6].replace('.', '/')
            if '/' in name:
                context = name
            elif len(imports[name]) == 1:
                context = next(iter(imports[name]))

    for kind, args, disabled in annotations:
        if kind in ('Accessor', 'Invoker'):
            key = 'value'
        elif kind == 'At':
            key = 'target'
        elif kind in ('Inject', 'Redirect', 'ModifyArg', 'ModifyArgs', 'ModifyVariable', 'ModifyConstant'):
            key = 'method'
        else:
            continue
        if key not in args:
            continue
        a, b = args[key]
        values = split(a+1, b-1) if words[a] == '{' else [(a, b)]
        for start, end in values:
            token = tokens[start]
            text = token[0][1:-1]
            if end != start+1 or not token[0].startswith('"') or token[0].startswith('"""'):
                text, verdict = '<expression>', 'manual review: expected string literal'
            elif disabled or disabled_mixin:
                verdict = 'manual review: remap disabled or unknown'
            else:
                left, right = args.get('value', (0, 0))
                at = words[left] if kind == 'At' and right == left+1 else None
                verdict = mappings.check(text, context, kind, at)
            if verdict:
                yield source.count('\n', 0, token.start()) + 1, text, verdict


def raise_walk_error(error):
    raise error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--mappings', required=True, type=Path)
    parser.add_argument('--from', dest='old', required=True)
    parser.add_argument('--to', required=True)
    args = parser.parse_args()
    try:
        mappings = Mappings(args.mappings, args.old, args.to)
        root = args.source
        directory = root.is_dir()
        paths = [root]
        if directory:
            paths = sorted(Path(folder) / name
                           for folder, _, files in os.walk(root, onerror=raise_walk_error)
                           for name in files if name.endswith('.java'))
        if not paths or any(path.suffix != '.java' for path in paths):
            parser.error('expected Java source files')
        found = False
        for path in paths:
            label = path.relative_to(root).as_posix() if directory else path.name
            try:
                for line, text, verdict in scan(path.read_text(encoding='utf-8-sig'), mappings):
                    print(f'{label}:{line}: {text} -> {verdict}')
                    found = True
            except ValueError as exc:
                parser.error(f'{label}: {exc}')
        return int(found)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main())
