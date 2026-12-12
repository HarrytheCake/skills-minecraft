"""Read and write SNBT the way FTB Quests (FTB Library) saves it, so a file that wasn't changed comes back byte-identical.

    python scripts/snbt.py roundtrip <file or folder> ...   # parse + write every .snbt, report any file that differs
    python scripts/snbt.py json <file>                      # print a file as JSON (typed numbers become plain numbers)

As a module (the same file ships in mc-inspect and mc-quests):
    data = snbt.load(path)            # Compound (a dict), List (a list), str, bool, Num
    snbt.dump(data, path)             # writes FTB's layout: tabs, sorted keys as read, no commas between lines
    snbt.plain(data)                  # plain Python (for JSON): Num -> int/float

Types kept for the round trip:
  Num       a number with its suffix as written: 4L, 1.0d, 0.5f, 1b, 3s, or none (int). Num.d(1.5) -> 1.5d.
  Compound  dict; .inline = written on one line ({ a: 1, b: 2 }).
  List      list; .layout = "multi" (one item per line), "inline" ([a, b]), or "wrap" (one compound hugging the
            brackets: [{ ... }] over several lines); .array = None or "B"/"I"/"L" for typed arrays ([L;1L]).
  Bare      an unquoted string value (rare in FTB files).
New values made in code get FTB's usual layout: compounds multi-line, lists of compounds multi-line (one compound:
"wrap"), lists of strings or numbers inline, empty ones as "{ }" / "[ ]". Standard library only.
"""
import json
import pathlib
import re
import sys

BARE_KEY = re.compile(r"^[A-Za-z0-9._+\-]+$")
NUMBER = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?([bBsSlLfFdD]?)$")


class Num:
    __slots__ = ("value", "suffix", "text")

    def __init__(self, value, suffix="", text=None):
        self.value, self.suffix, self.text = value, suffix, text

    @classmethod
    def d(cls, v):  # double, FTB's x/y/size
        return cls(float(v), "d")

    @classmethod
    def L(cls, v):  # long, FTB's item counts
        return cls(int(v), "L")

    @classmethod
    def f(cls, v):
        return cls(float(v), "f")

    def __repr__(self):
        return f"Num({self.literal()})"

    def __eq__(self, other):
        return isinstance(other, Num) and self.value == other.value and self.suffix.lower() == other.suffix.lower()

    def __hash__(self):
        return hash((self.value, self.suffix.lower()))

    def literal(self):
        if self.text is not None:
            return self.text
        v = self.value
        if self.suffix.lower() in ("f", "d") or isinstance(v, float):
            s = repr(float(v))
            if "e" in s or "E" in s:
                s = format(float(v), "f").rstrip("0")
                s = s + "0" if s.endswith(".") else s
        else:
            s = str(int(v))
        return s + self.suffix


class Compound(dict):
    inline = None  # True/False as read; None (made in code) = multi-line, or inline inside an inline parent
    tail = "\n"  # what followed the root value in its file (FTB writes "\n"; some packs have none)
    comments = 0  # // comment lines skipped while reading (writing drops them)


class List(list):
    layout = None  # None = choose on write
    array = None
    pad = False  # inline written as [ a, b ] rather than [a, b]


class Bare(str):
    pass


class SNBTError(ValueError):
    pass


class _Parser:
    def __init__(self, text):
        self.s, self.i, self.n = text, 0, len(text)
        self.comments = 0

    def err(self, msg):
        line = self.s.count("\n", 0, self.i) + 1
        raise SNBTError(f"line {line}: {msg}")

    def ws(self, commas=True):
        s, n = self.s, self.n
        while self.i < n:
            c = s[self.i]
            if c in " \t\r\n" or (commas and c == ","):
                self.i += 1
            elif c == "/" and s.startswith("//", self.i):
                self.comments += 1
                end = s.find("\n", self.i)
                self.i = n if end < 0 else end
            else:
                break

    def peek(self):
        return self.s[self.i] if self.i < self.n else ""

    def value(self):
        self.ws(False)
        c = self.peek()
        if c == "{":
            return self.compound()
        if c == "[":
            return self.list()
        if c in "\"'":
            return self.string()
        return self.bare()

    def string(self):
        q = self.s[self.i]
        self.i += 1
        out = []
        while True:
            if self.i >= self.n:
                self.err("string not closed")
            c = self.s[self.i]
            if c == "\\":
                nxt = self.s[self.i + 1: self.i + 2]
                out.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
                self.i += 2
                continue
            if c == q:
                self.i += 1
                return "".join(out)
            out.append(c)
            self.i += 1

    def bare(self):
        start = self.i
        while self.i < self.n and self.s[self.i] not in " \t\r\n,]}:;":
            self.i += 1
        tok = self.s[start:self.i]
        if not tok:
            self.err(f"unexpected {self.peek()!r}")
        if tok == "true":
            return True
        if tok == "false":
            return False
        m = NUMBER.match(tok)
        if m:
            num, suffix = tok[: len(tok) - len(m.group(3))], m.group(3)
            is_float = suffix.lower() in ("f", "d") or "." in num or "e" in num.lower()
            return Num(float(num) if is_float else int(num), suffix, tok)
        return Bare(tok)

    def key(self):
        self.ws()
        if self.peek() in "\"'":
            return self.string()
        start = self.i
        while self.i < self.n and self.s[self.i] not in " \t\r\n:":
            self.i += 1
        if start == self.i:
            self.err("missing key")
        return self.s[start:self.i]

    def compound(self):
        c = Compound()
        c.inline = "\n" not in self.s[self.i: self._close(self.i)]
        self.i += 1  # {
        while True:
            self.ws()
            if self.peek() == "}":
                self.i += 1
                return c
            if not self.peek():
                self.err("compound not closed")
            k = self.key()
            self.ws(False)
            if self.peek() != ":":
                self.err(f"expected ':' after key {k!r}")
            self.i += 1
            c[k] = self.value()

    def _close(self, open_at):
        """Index of the bracket that closes the one at open_at (strings skipped)."""
        depth, i, s = 0, open_at, self.s
        while i < self.n:
            ch = s[i]
            if ch in "\"'":
                q = ch
                i += 1
                while i < self.n and s[i] != q:
                    i += 2 if s[i] == "\\" else 1
            elif ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
                if depth == 0:
                    return i
            i += 1
        return self.n

    def list(self):
        open_at = self.i
        self.i += 1  # [
        lst = List()
        m = re.match(r"([BIL]);", self.s[self.i: self.i + 2])
        if m:
            lst.array = m.group(1)
            self.i += 2
        after = self.s[self.i: self.i + 1]
        lst.pad = after == " "
        while True:
            self.ws()
            if self.peek() == "]":
                close_at = self.i
                self.i += 1
                break
            if not self.peek():
                self.err("list not closed")
            lst.append(self.value())
        body = self.s[open_at:close_at + 1]
        if after in ("\n", "\r"):
            lst.layout = "multi"
        elif len(lst) == 1 and "\n" in body and (
                (isinstance(lst[0], Compound) and not lst[0].inline) or (isinstance(lst[0], List) and lst[0].layout == "multi")):
            lst.layout = "wrap"
        else:
            lst.layout = "inline"
        return lst


def loads(text):
    p = _Parser(text.lstrip("\ufeff"))
    v = p.value()
    end = p.i
    p.ws()
    if p.i != p.n:
        p.err("text after the end of the value")
    if isinstance(v, (Compound, List)):
        v.tail = text[end:]
        v.comments = p.comments
    return v


def load(path):
    return loads(pathlib.Path(path).read_text(encoding="utf-8"))


def _q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'


def _key(k):
    return k if BARE_KEY.match(k) else _q(k)


def _list_layout(lst):
    if lst.layout:
        return lst.layout
    if lst and all(isinstance(x, Compound) for x in lst):
        return "wrap" if len(lst) == 1 and not lst[0].inline else "multi"
    return "multi" if len(lst) > 1 and all(isinstance(x, str) for x in lst) else "inline"  # FTB: 2+ strings, one per line


def _inline(v, parent_inline):
    flag = getattr(v, "inline", None) if isinstance(v, dict) else None
    return parent_inline if flag is None else flag


def _w(v, depth, inline=False):
    t = "\t"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, Num):
        return v.literal()
    if isinstance(v, (int, float)):
        return Num(v, "d" if isinstance(v, float) else "").literal()
    if isinstance(v, Bare):
        return str(v)
    if isinstance(v, str):
        return _q(v)
    if isinstance(v, dict):
        if not v:
            return "{ }"
        if _inline(v, inline):
            return "{ " + ", ".join(f"{_key(k)}: {_w(x, depth, True)}" for k, x in v.items()) + " }"
        body = "".join(f"{t * (depth + 1)}{_key(k)}: {_w(x, depth + 1)}\n" for k, x in v.items())
        return "{\n" + body + t * depth + "}"
    if isinstance(v, list):
        arr = getattr(v, "array", None)
        head = f"[{arr};" if arr else "["
        if not v:
            return head + " ]" if not arr else head + "]"
        own = getattr(v, "layout", None)
        layout = own or ("inline" if inline else _list_layout(v if isinstance(v, List) else List(v)))
        if layout == "inline":
            pad = " " if getattr(v, "pad", False) else ""
            return head + pad + ", ".join(_w(x, depth, True) for x in v) + pad + "]"
        if layout == "wrap":
            return head + _w(v[0], depth) + "]"
        return head + "\n" + "".join(f"{t * (depth + 1)}{_w(x, depth + 1)}\n" for x in v) + t * depth + "]"
    raise TypeError(f"can't write {type(v).__name__} as SNBT")


def dumps(v):
    return _w(v, 0) + getattr(v, "tail", "\n")


def dump(v, path):
    pathlib.Path(path).write_text(dumps(v), encoding="utf-8", newline="\n")


def plain(v):
    if isinstance(v, Num):
        return v.value
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [plain(x) for x in v]
    return v


def _files(args):
    for a in args:
        p = pathlib.Path(a)
        yield from (sorted(p.rglob("*.snbt")) if p.is_dir() else [p])


def main(argv):
    if len(argv) < 2 or argv[0] not in ("roundtrip", "json"):
        sys.exit(__doc__)
    if argv[0] == "json":
        print(json.dumps(plain(load(argv[1])), ensure_ascii=False, indent=1))
        return
    bad = total = 0
    for f in _files(argv[1:]):
        total += 1
        raw = f.read_bytes().decode("utf-8").replace("\r\n", "\n")
        try:
            data = loads(raw)
            out = dumps(data)
        except SNBTError as e:
            bad += 1
            print(f"PARSE ERROR {f}: {e}")
            continue
        if getattr(data, "comments", 0):
            bad += 1
            print(f"COMMENTS {f}: {data.comments} // comment line(s); writing this file would drop them")
            continue
        if out != raw:
            bad += 1
            a, b = raw.splitlines(), out.splitlines()
            n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            print(f"DIFFERS {f} line {n + 1}:\n  file:  {a[n] if n < len(a) else '<end>'}\n  wrote: {b[n] if n < len(b) else '<end>'}")
    print(f"{total - bad}/{total} files round-trip byte-identical")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
