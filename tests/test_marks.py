import base64
import struct
import zlib

import pytest

from firm_memory.marks import resolve

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')


def test_explicit_local_mark(tmp_path):
    (tmp_path/'Co_2-v1.png').write_bytes(PNG)
    assert resolve(tmp_path, 'Co_2-v1') == PNG
    with pytest.raises(FileNotFoundError):
        resolve(tmp_path, 'Cos')


@pytest.mark.parametrize('key', ['../abc', '/abs', 'sub/a', 'name.png', '', 'Märk', 'a\\b', 'x\n'])
def test_unsafe_id(tmp_path,key):
    with pytest.raises(ValueError):
        resolve(tmp_path,key)


def test_symlinks(tmp_path):
    (tmp_path/'m.png').write_bytes(PNG)
    (tmp_path/'x.png').symlink_to(tmp_path/'m.png')
    (tmp_path/'alias').symlink_to(tmp_path,target_is_directory=True)
    with pytest.raises(ValueError):
        resolve(tmp_path,'x')
    with pytest.raises(ValueError):
        resolve(tmp_path/'alias','m')


def test_reject_bad_png(tmp_path):
    header=PNG[12:16]+struct.pack('>II',8192,8192)+PNG[24:29]
    huge=PNG[:12]+header+struct.pack('>I',zlib.crc32(header))+PNG[33:]
    for data in (b'', b'not a png', PNG[:29], PNG[:-12], PNG[:33]+PNG[-12:], PNG[:42]+b"X"+PNG[43:], huge, PNG[:17]+b'\xff'+PNG[18:], PNG+b'x'*5_500_000):
        (tmp_path/'a.png').write_bytes(data)
        with pytest.raises(ValueError):
            resolve(tmp_path,'a')


def chunk(name, payload):
    return struct.pack('>I',len(payload))+name+payload+struct.pack('>I',zlib.crc32(name+payload))


def test_strip_source_metadata_but_preserve_color_and_transparency(tmp_path):
    srgb=chunk(b'sRGB',b'\x00')
    text=chunk(b'tEXt',b'Comment\x00Internal draft')
    extra=b''.join(chunk(k,b'private') for k in (b'iTXt',b'zTXt',b'eXIf',b'iCCP',b'vpAg'))
    (tmp_path/'m.png').write_bytes(PNG[:33]+srgb+text+extra+PNG[33:-12]+text+PNG[-12:])
    assert resolve(tmp_path,'m')==PNG[:33]+srgb+PNG[33:]


def test_preserve_indexed_png(tmp_path):
    header=chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,3,0,0,0))
    data=PNG[:8]+header+chunk(b'PLTE',bytes([0,128,255]))+chunk(b'tRNS',b'\x80')
    expected=data+chunk(b'IDAT',zlib.compress(b'\x00\x00'))+PNG[-12:]
    (tmp_path/'m.png').write_bytes(expected)
    assert resolve(tmp_path,'m')==expected


def test_reject_unknown_critical_chunk(tmp_path):
    (tmp_path/'m.png').write_bytes(PNG[:33]+chunk(b'BAAD',b'x')+PNG[33:])
    with pytest.raises(ValueError):
        resolve(tmp_path,'m')
