"""Preview or capture one explicitly identified Java client window."""
import argparse
import ctypes as c
import os
import struct
import subprocess
import sys
import zlib
from contextlib import ExitStack
from ctypes import wintypes as w
from pathlib import Path, PureWindowsPath


def png(width, height, pixels):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))

    stride = width * 4
    solid = pixels[2::-1] * width
    varied = False
    rows = bytearray()
    for start in range(0, len(pixels), stride):
        bgra = pixels[start:start + stride]
        rgb = bytearray(width * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
        rows.append(0)  # no PNG filtering
        rows.extend(rgb)
        varied |= rgb != solid
    if not varied:
        raise ValueError('blank frame')
    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(rows, 1))
            + chunk(b'IEND', b''))


def bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = result, args
    return fn


def checked(value):
    if not value:
        raise ValueError('Windows call failed')
    return value


def capture(hwnd, pid):
    user = c.WinDLL('user32')
    gdi = c.WinDLL('gdi32')
    kernel = c.WinDLL('kernel32')
    handle, ptr, uint = c.c_void_p, c.c_void_p, w.UINT
    with ExitStack() as cleanup:
        process = checked(bind(kernel, 'OpenProcess', handle, w.DWORD, w.BOOL, w.DWORD)(
            0x101000, False, pid))  # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
        cleanup.callback(bind(kernel, 'CloseHandle', w.BOOL, handle), process)
        image = c.create_unicode_buffer(32768)
        length = w.DWORD(len(image))
        query = bind(kernel, 'QueryFullProcessImageNameW', w.BOOL, handle, w.DWORD, w.LPWSTR, ptr)
        checked(query(process, 0, image, c.byref(length)))
        if Path(image.value).name.lower() not in ('java.exe', 'javaw.exe'):
            raise ValueError('expected Java')

        def window():
            owner = w.DWORD()
            thread = checked(bind(user, 'GetWindowThreadProcessId', w.DWORD, handle, ptr)(
                hwnd, c.byref(owner)))
            if (owner.value != pid or not bind(user, 'IsWindow', w.BOOL, handle)(hwnd)
                    or bind(user, 'GetAncestor', handle, handle, uint)(hwnd, 2) != hwnd
                    or not bind(user, 'IsWindowVisible', w.BOOL, handle)(hwnd)
                    or bind(user, 'IsIconic', w.BOOL, handle)(hwnd)
                    or bind(kernel, 'WaitForSingleObject', w.DWORD, handle, w.DWORD)(process, 0) != 258):
                raise ValueError('invalid window or owner')
            rect = w.RECT()
            checked(bind(user, 'GetClientRect', w.BOOL, handle, ptr)(hwnd, c.byref(rect)))
            return rect.right, rect.bottom, thread

        width, height, thread = window()
        if not (0 < width <= 8192 and 0 < height <= 8192 and width * height <= 16777216):
            raise ValueError('invalid dimensions')
        dc = checked(bind(gdi, 'CreateCompatibleDC', handle, handle)(None))
        cleanup.callback(bind(gdi, 'DeleteDC', w.BOOL, handle), dc)
        # BITMAPINFOHEADER: negative height requests top-down, 32-bit BI_RGB.
        info = c.create_string_buffer(struct.pack('<IiiHH24x', 40, width, -height, 1, 32))
        bits = ptr()
        create = bind(gdi, 'CreateDIBSection', handle, handle, ptr, uint, ptr, handle, w.DWORD)
        bitmap = checked(create(dc, info, 0, c.byref(bits), None, 0))
        cleanup.callback(bind(gdi, 'DeleteObject', w.BOOL, handle), bitmap)
        checked(bits.value)
        select = bind(gdi, 'SelectObject', handle, handle, handle)
        old = checked(select(dc, bitmap))
        cleanup.callback(select, dc, old)
        checked(bind(user, 'PrintWindow', w.BOOL, handle, handle, uint)(hwnd, dc, 1))  # PW_CLIENTONLY
        checked(bind(gdi, 'GdiFlush', w.BOOL)())
        if window() != (width, height, thread):
            raise ValueError('window changed')
        pixels = c.string_at(bits, width * height * 4)
    return png(width, height, pixels)


def check_output(path):
    # Inspect each component without following a junction, symlink or cloud redirect.
    out = PureWindowsPath(path)
    kernel = c.WinDLL('kernel32', use_last_error=True)
    drive = bind(kernel, 'GetDriveTypeW', w.UINT, w.LPCWSTR)
    if out.drive.startswith('\\') or drive(out.anchor) not in (2, 3, 6):
        raise ValueError('choose a known local drive')
    attributes = bind(kernel, 'GetFileAttributesW', w.DWORD, w.LPCWSTR)
    for parent in reversed(list(out.parents)[:-1]):  # drive root already checked
        flags = attributes(str(parent))
        if flags & 0x400 or not flags & 0x10:  # includes INVALID_FILE_ATTRIBUTES
            raise ValueError('choose an existing local directory without redirects')
    if attributes(str(out)) != 0xffffffff:
        raise FileExistsError
    if c.get_last_error() != 2:  # ERROR_FILE_NOT_FOUND
        raise OSError


def publish(out, data):
    sibling = out.with_name('.winshot-' + os.urandom(12).hex() + '.tmp')
    stream = sibling.open('xb')
    try:
        with stream:
            stream.write(data)
        os.rename(sibling, out)  # Windows refuses an existing destination
    except BaseException:
        sibling.unlink(missing_ok=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--hwnd', required=True, type=lambda s: int(s, 0))
    parser.add_argument('--pid', required=True, type=int)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--capture', action='store_true')
    args = parser.parse_args(argv)
    if not 0 < args.hwnd <= 0xffffffff or not 0 < args.pid <= 0xffffffff:
        parser.error('expected positive 32-bit identifiers')
    out = PureWindowsPath(args.out)
    if (out.suffix.lower() != '.png' or out.drive.startswith('\\')
            or (out.drive and not out.root) or '..' in out.parts
            or ':' in str(out)[len(out.drive):]):
        parser.error('choose a new local .png file')
    if not args.capture:
        print(f'Preview: HWND {args.hwnd:#x}, PID {args.pid}; no window checked or file written.')
        return 0
    try:
        if sys.platform != 'win32':
            raise ValueError('capture requires Windows')
        target = args.out if out.is_absolute() else Path(os.path.abspath(args.out))
        check_output(target)
        # PrintWindow can hang. The disposable child has no output path.
        code = ("import runpy, sys; capture = runpy.run_path(sys.argv[1])['capture']; "
                "sys.stdout.buffer.write(capture(int(sys.argv[2]), int(sys.argv[3])))")
        # Kill the interpreter itself on timeout, not a venv redirector.
        interpreter = getattr(sys, '_base_executable', None) or sys.executable
        result = subprocess.run([interpreter, '-I', '-B', '-c', code, __file__,
                                 str(args.hwnd), str(args.pid)], capture_output=True, timeout=10)
        if result.returncode or not result.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('capture failed: check Java window, ownership and nonblank rendering')
        check_output(target)
        publish(target, result.stdout)
        print('PNG written; inspect manually before use.')
        return 0
    except subprocess.TimeoutExpired:
        print('capture timed out', file=sys.stderr)
    except FileExistsError:
        print('output exists', file=sys.stderr)
    except OSError:
        print('cannot start worker or write output', file=sys.stderr)
    except ValueError as error:
        print(error, file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
