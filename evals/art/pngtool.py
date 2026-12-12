"""Write a PNG from a JSON pixel grid. Given to every run of the art comparison, whatever the condition.

    python pngtool.py grid.json out.png

grid.json: a list of rows; each row a list of "#rrggbb" or "#rrggbbaa" strings, "" (or null) for a clear pixel.
All rows must be the same length. Standard library only.
"""
import json
import struct
import sys
import zlib


def parse(c):
    if not c:
        return (0, 0, 0, 0)
    c = c.lstrip("#")
    if len(c) == 6:
        c += "ff"
    if len(c) != 8:
        raise ValueError(f"bad colour {c!r}")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4, 6))


def write_png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for p in row for v in p) for row in rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    grid = json.load(open(sys.argv[1], encoding="utf-8"))
    rows = [[parse(c) for c in row] for row in grid]
    if len({len(r) for r in rows}) != 1:
        sys.exit("rows differ in length")
    write_png(sys.argv[2], rows)
    print(f"wrote {sys.argv[2]} ({len(rows[0])}x{len(rows)})")


if __name__ == "__main__":
    main()
