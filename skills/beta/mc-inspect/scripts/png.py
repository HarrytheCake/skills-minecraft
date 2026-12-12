"""Read and write PNG files with the standard library: enough for Minecraft textures (8/16-bit, palette, grey,
RGB, RGBA; interlaced too). Shared by inspect_textures.py; the reader is the one in minecraft-style-art's
check_texture.py, taking bytes too.
"""
import pathlib
import struct
import zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"


class PngError(Exception):
    pass


def read_png(path_or_bytes):
    """Return (width, height, rows of (r, g, b, a) tuples) from a file path or the file's bytes."""
    data = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else pathlib.Path(path_or_bytes).read_bytes()
    if not data.startswith(PNG_SIG):
        raise PngError("not a PNG file")
    pos, idat, palette, trns = 8, [], None, None
    width = height = depth = ctype = interlace = None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif kind == b"tRNS":
            trns = chunk
        elif kind == b"IDAT":
            idat.append(chunk)
        elif kind == b"IEND":
            break
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise PngError(f"unknown colour type {ctype}")
    raw = zlib.decompress(b"".join(idat))
    bits = depth * channels
    bpp = max(1, bits // 8)

    def unfilter(i, w, h):
        stride = (w * bits + 7) // 8
        rows, prev = [], bytearray(stride)
        for _ in range(h):
            f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
            i += 1 + stride
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                if f == 1:
                    line[x] = (line[x] + a) & 255
                elif f == 2:
                    line[x] = (line[x] + b) & 255
                elif f == 3:
                    line[x] = (line[x] + (a + b) // 2) & 255
                elif f == 4:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            rows.append(line)
            prev = line
        return rows, i

    def pixels(line, w):
        if depth == 16:
            samples = [line[k] for k in range(0, len(line), 2)]  # high byte
        elif depth == 8:
            samples = list(line)
        else:
            per, mask = 8 // depth, (1 << depth) - 1
            samples = [(byte >> (8 - depth * (k + 1))) & mask for byte in line for k in range(per)]
        samples = samples[:w * channels]
        px = []
        for x in range(w):
            s = samples[x * channels:(x + 1) * channels]
            if ctype == 3:
                r, g, b = palette[s[0]]
                a = trns[s[0]] if trns and s[0] < len(trns) else 255
            elif ctype == 0:
                v = s[0] * 255 // ((1 << depth) - 1) if depth < 8 else s[0]
                r = g = b = v
                a = 255
            elif ctype == 4:
                r = g = b = s[0]
                a = s[1]
            elif ctype == 2:
                r, g, b = s
                a = 255
            else:
                r, g, b, a = s
            px.append((r, g, b, a))
        return px

    if not interlace:
        rows, _ = unfilter(0, width, height)
        return width, height, [pixels(line, width) for line in rows]
    out = [[(0, 0, 0, 0)] * width for _ in range(height)]
    i = 0
    for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)):
        w, h = (width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy
        if w <= 0 or h <= 0:
            continue
        rows, i = unfilter(i, w, h)  # Adam7: each pass is a small image of its own
        for k, line in enumerate(rows):
            for j, p in enumerate(pixels(line, w)):
                out[y0 + k * dy][x0 + j * dx] = p
    return width, height, out


def write_png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for p in row for v in p) for row in rows)
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    pathlib.Path(path).write_bytes(PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                                   + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def scale_up(rows, k):
    return [[p for p in row for _ in range(k)] for row in rows for _ in range(k)]
