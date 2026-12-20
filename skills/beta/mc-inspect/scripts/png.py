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


def read_png(path_or_bytes, *, max_side=None):
    """Return width, height, RGBA rows. For bounded inspection pass size-limited bytes and max_side."""
    data = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else pathlib.Path(path_or_bytes).read_bytes()
    if not data.startswith(PNG_SIG):
        raise PngError("not a PNG file")
    pos, idat, palette, trns = 8, [], None, None
    width = height = depth = ctype = interlace = None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if max_side is not None:
            end = pos + 8 + length
            if end + 4 > len(data) or zlib.crc32(data[pos + 4:end]) != int.from_bytes(data[end:end + 4], 'big'):
                raise PngError('truncated or corrupt PNG chunk')
            if (pos == 8) != (kind == b'IHDR') or len(idat) > 8192:
                raise PngError('invalid header or too many data chunks')
            if kind == b'PLTE' and (not 0 < length <= 768 or length % 3):
                raise PngError('invalid PNG palette')
            if kind == b'acTL' or (kind == b'tRNS' and (ctype != 3 or length > 256)):
                raise PngError('export a single RGBA frame for animation or keyed transparency')
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, compression, filtering, interlace = struct.unpack(">IIBBBBB", chunk)
            if max_side is not None:
                if not (1 <= width <= max_side and 1 <= height <= max_side):
                    raise PngError(f'expected 1..{max_side} pixels per side')
                depths = {0: (1, 2, 4, 8, 16), 3: (1, 2, 4, 8)}
                if compression or filtering or interlace > 1 or depth not in depths.get(ctype, (8, 16)):
                    raise PngError('unsupported PNG header')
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
    adam7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
    bits = depth * channels
    if max_side is None:
        raw = zlib.decompress(b"".join(idat))
    else:
        if kind != b'IEND' or length or (ctype == 3 and not palette):
            raise PngError('incomplete PNG')
        size = 0
        for x0, y0, dx, dy in adam7 if interlace else ((0, 0, 1, 1),):
            w, h = len(range(x0, width, dx)), len(range(y0, height, dy))
            if w:
                size += h * (1 + (w * bits + 7) // 8)
        decoder = zlib.decompressobj()
        raw = decoder.decompress(b''.join(idat), size + 1)
        if len(raw) != size or not decoder.eof or decoder.unused_data:
            raise PngError('wrong PNG data length')
    bpp = max(1, bits // 8)

    def unfilter(i, w, h):
        stride = (w * bits + 7) // 8
        rows, prev = [], bytearray(stride)
        for _ in range(h):
            f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
            if max_side is not None and f > 4:
                raise PngError('invalid scanline filter')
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
    for x0, y0, dx, dy in adam7:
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
