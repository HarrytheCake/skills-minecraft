"""Read binary NBT (structure templates, `.nbt` files) with the standard library. Read-only.

    tag = read_nbt(data)          # bytes of a gzipped or raw NBT file -> Python values
    size, blocks = structure(tag) # a structure template -> (x, y, z), [((x, y, z), "ns:block", {props})]

Compounds become dicts, lists and arrays become lists, numbers stay numbers. Java edition, big-endian.
"""
import gzip
import struct
import zlib


class NbtError(Exception):
    pass


def read_nbt(data):
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    elif data[:1] == b"\x78":
        data = zlib.decompress(data)
    if not data or data[0] != 10:
        raise NbtError("not an NBT compound")
    r = _Reader(data)
    r.pos = 1
    r.string()  # root name
    return r.payload(10)


class _Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, fmt):
        n = struct.calcsize(fmt)
        if self.pos + n > len(self.data):
            raise NbtError("file ends early")
        v = struct.unpack_from(fmt, self.data, self.pos)
        self.pos += n
        return v[0] if len(v) == 1 else v

    def string(self):
        n = self.take(">H")
        s = self.data[self.pos:self.pos + n].decode("utf-8", "replace")
        self.pos += n
        return s

    def payload(self, t):
        if t == 1:
            return self.take(">b")
        if t == 2:
            return self.take(">h")
        if t == 3:
            return self.take(">i")
        if t == 4:
            return self.take(">q")
        if t == 5:
            return self.take(">f")
        if t == 6:
            return self.take(">d")
        if t in (7, 11, 12):
            n = self.take(">i")
            fmt = {7: "b", 11: "i", 12: "q"}[t]
            v = list(struct.unpack_from(f">{n}{fmt}", self.data, self.pos))
            self.pos += n * struct.calcsize(fmt)
            return v
        if t == 8:
            return self.string()
        if t == 9:
            et, n = self.take(">b"), self.take(">i")
            return [self.payload(et) for _ in range(n)]
        if t == 10:
            out = {}
            while True:
                et = self.take(">b")
                if et == 0:
                    return out
                name = self.string()
                out[name] = self.payload(et)
        raise NbtError(f"unknown tag type {t}")


def structure(tag):
    """A vanilla structure template (also used by Immersive Engineering and others for multiblocks)."""
    size = tuple(tag.get("size", [0, 0, 0]))
    palette = tag.get("palette") or (tag.get("palettes") or [[]])[0]
    states = [(p.get("Name", "minecraft:air"), p.get("Properties", {})) for p in palette]
    blocks = []
    for b in tag.get("blocks", []):
        s = b.get("state", 0)
        name, props = states[s] if 0 <= s < len(states) else ("?", {})
        blocks.append((tuple(b.get("pos", [0, 0, 0])), name, props))
    return size, blocks
