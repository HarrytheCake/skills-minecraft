"""Compose a 1280x720 cover and 320x180 proof locally. No model download or network calls."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

FORMATS = {'.png': 'png_pipe', '.jpg': 'jpeg_pipe', '.jpeg': 'jpeg_pipe', '.mp4': 'mov'}


def source(path, at=None):
    kind = FORMATS.get(path.suffix.lower())
    if not path.is_file() or not kind or ((kind == 'mov') != (at is not None)):
        raise ValueError('use PNG/JPEG or specify --at in seconds for a local MP4')
    if at is not None and (not math.isfinite(at) or at < 0):
        raise ValueError('invalid frame time')
    seek = ['-ss', str(at)] if at is not None else []
    return ['-protocol_whitelist', 'file', '-f', kind, *seek, '-i', str(path.resolve())]


def ffmpeg(folder, args, logs=False):
    result = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-v', 'info' if logs else 'error',
                             '-n', '-xerror', *args], cwd=folder, capture_output=True, timeout=60)
    if result.returncode:
        raise ValueError('FFmpeg failed; check inputs, font and drawtext/bbox availability')
    return result.stderr if logs else result.stdout


def size_title(folder):
    # Measure actual glyphs rather than assuming equal widths for Latin and CJK text.
    size = 104
    for _ in range(3):
        text = f'drawtext=fontfile=type.ttf:textfile=title.txt:expansion=none:fontcolor=white:fontsize={size}:x=20:y=20'
        log = ffmpeg(folder, ['-f', 'lavfi', '-i', 'color=black:s=4096x256', '-vf', text + ',bbox=min_val=40',
                              '-frames:v', '1', '-f', 'null', '-'], logs=True)
        found = re.search(rb'\bw:(\d+)\s+h:(\d+)', log)
        if not found:
            raise ValueError('no visible title; check the font and text')
        width, height = map(int, found.groups())
        if width <= 1100 and height <= 112:
            return size
        size = int(size * min(1080 / width, 110 / height))
        if size < 52:
            break
    raise ValueError('title too long for a readable cover; shorten it')


def compose(args):
    if not args.title.strip() or len(args.title) > 80 or not args.title.isprintable():
        raise ValueError('choose a short, printable one-line title')
    inputs = source(args.frame, args.at)
    if args.background:
        inputs += source(args.background)
    if args.max_bytes <= 0:
        raise ValueError('set a positive byte limit')
    if not args.render:
        print(json.dumps(dict(mode='preview-only', background=bool(args.background), size=[1280, 720],
                              title=args.title, max_bytes=args.max_bytes)))
        return
    out = args.render.absolute()
    proof = out.with_name(out.stem + '-small.jpg')
    if out.suffix.lower() != '.jpg' or any(p.exists() or p.is_symlink() for p in (out, proof)):
        raise ValueError('choose a new .jpg and unused -small.jpg path')
    if not args.font or not args.font.is_file() or args.font.suffix.lower() not in ('.ttf', '.ttc', '.otf'):
        raise ValueError('use --font with an installed, licensed TTF, TTC or OTF')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)
        shutil.copyfile(args.font, folder / 'type.ttf')
        (folder / 'title.txt').write_text(args.title.strip(), encoding='utf-8')
        size = size_title(folder)
        cover = 'scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1'
        if args.background:
            layout = (f'[1:v:0]{cover},eq=brightness=-0.16[bg];'
                      '[0:v:0]scale=1160:510:force_original_aspect_ratio=decrease,setsar=1,'
                      'pad=iw+8:ih+8:4:4:color=white[shot];[bg][shot]overlay=(W-w)/2:(552-h)/2:shortest=1')
        else:
            layout = f'[0:v:0]{cover}'
        filters = (layout + ',drawbox=x=0:y=552:w=iw:h=168:color=0x0b1322@0.94:t=fill,'
                   'drawbox=x=48:y=582:w=12:h=108:color=0x70ecb2:t=fill,'
                   'drawtext=fontfile=type.ttf:textfile=title.txt:expansion=none:fontcolor=white:'
                   f'fontsize={size}:x=88:y=636-text_h/2,split[large][copy];[copy]scale=320:180[small]')
        outputs = [(out, 'large', 'cover.jpg', 1280, 720), (proof, 'small', 'proof.jpg', 320, 180)]
        command = inputs + ['-filter_complex', filters]
        for _, label, temp, _, _ in outputs:
            command += ['-map', '[' + label + ']', '-frames:v', '1', '-q:v', '2', '-map_metadata', '-1', temp]
        ffmpeg(folder, command)
        for _, _, temp, width, height in outputs:
            path = folder / temp
            if not path.is_file() or not path.stat().st_size:
                raise ValueError('no frame rendered; check source time')
            if path.stat().st_size > args.max_bytes:
                raise ValueError('render exceeds byte limit')
            pixels = ffmpeg(folder, source(path) + ['-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'])
            if len(pixels) != width * height * 3:
                raise ValueError('image failed decode or size check')
        for dest, _, temp, _, _ in outputs:
            with dest.open('xb') as target:
                target.write((folder / temp).read_bytes())
    print(json.dumps(dict(status='rendered-needs-review', sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                          size=[1280, 720], bytes=out.stat().st_size, font_pixels=size)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frame', type=Path)
    parser.add_argument('--at', type=float, help='source MP4 time in seconds')
    parser.add_argument('--title', required=True)
    parser.add_argument('--font', type=Path)
    parser.add_argument('--background', type=Path, help='optional approved local background; inset the game frame')
    parser.add_argument('--max-bytes', type=int, default=2000000)
    parser.add_argument('--render', type=Path, metavar='NEW.jpg')
    args = parser.parse_args()
    try:
        compose(args)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
