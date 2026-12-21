"""Resolve exact PNG identifiers in a caller-selected directory of authorized marks.

The caller is responsible for checking rights before placing files in the directory.
There is no network or reference-library fallback.
"""
import os
from pathlib import Path
import re
import stat
import struct
import zlib

# ICC profiles can carry free-form author and copyright fields.
_RENDER_CHUNKS = {b'PLTE', b'IDAT', b'tRNS', b'gAMA', b'sRGB', b'cHRM', b'sBIT'}
_MAX_BYTES = 5 * 1024 * 1024


def resolve(folder: Path, asset_id: str) -> bytes:
    """Validate framing and drop ancillary metadata without decoding pixels."""
    if not isinstance(asset_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', asset_id):
        raise ValueError('Expected a local mark identifier')
    source = folder / (asset_id + '.png')
    if folder.is_symlink() or not stat.S_ISREG(source.lstat().st_mode):
        raise ValueError('Expected a regular file inside the approved mark directory')
    flags = getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with open(source, 'rb', opener=lambda p, f: os.open(p, f | flags)) as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_BYTES:
            raise ValueError('Expected a regular PNG of at most 5 MiB')
        data = f.read(_MAX_BYTES + 1)
    if not (57 <= len(data) <= _MAX_BYTES and
            data.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') and
            data.endswith(b'\x00\x00\x00\x00IEND\xae\x42\x60\x82') and
            zlib.crc32(data[12:29]) == int.from_bytes(data[29:33], 'big')):
        raise ValueError('Invalid mark PNG framing')
    width, height = struct.unpack('>II', data[16:24])
    if not (1 <= width <= 4096 and 1 <= height <= 4096):
        raise ValueError('Mark dimensions must be 1 to 4096 pixels per side')
    offset = 33
    clean = bytearray(data[:33])
    pixels = False
    while offset < len(data) - 12:
        length = int.from_bytes(data[offset:offset+4], 'big')
        end = offset + length + 12
        if end > len(data) - 12 or zlib.crc32(data[offset+4:end-4]) != int.from_bytes(data[end-4:end], 'big'):
            raise ValueError('Invalid mark PNG chunk')
        kind = data[offset+4:offset+8]
        if kind in _RENDER_CHUNKS:
            clean.extend(data[offset:end])
        elif not 97 <= kind[0] <= 122:
            raise ValueError('Unexpected critical mark PNG chunk')
        pixels |= kind == b'IDAT' and length > 0
        offset = end
    if not pixels:
        raise ValueError('Missing mark PNG data')
    clean.extend(data[-12:])
    return bytes(clean)
