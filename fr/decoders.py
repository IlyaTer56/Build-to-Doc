"""Validated asset decoding. Unknown high entropy is not proof of encryption."""
import base64
import bz2
import gzip
import hashlib
import json
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024


def structured_text(data):
    text = data.decode('utf-8-sig')
    if text.lstrip().startswith('<'):
        ET.fromstring(text)
        return 'xml'
    if text.lstrip().startswith(('{', '[')):
        json.loads(text)
        return 'json'
    raise ValueError('Decoded content is not validated XML/JSON')


class SF2Decoder:
    """Profile verified on SF2 2.36.0, metadata v29. No brute force.

    GGJGDGABIPG .cctor: XOR arrays, cut at U+E44F, Base64.
    CIEGMEIFKKA 0x2b58f9c: fields 2801/2802 (key).
    DAIFNJNFIDE 0x2b591f0: fields 2814/2815 (IV).
    JOLHGFFBMLK.OPICDIFPLHG 0x2e479d8: Base64 -> AES-CBC/PKCS7.
    Other builds must be investigated rather than assumed compatible.
    """
    name = 'sf2-2.36-v29-aes-cbc'

    def __init__(self, metadata):
        b = Path(metadata).read_bytes()
        if len(b) < 104 or struct.unpack_from('<II', b) != (0xFAB11BAF, 29):
            raise ValueError('SF2 profile requires IL2CPP metadata v29')
        def u(off): return struct.unpack_from('<I', b, off)[0]
        strings = u(24)
        fields, fsize = u(96), u(100)
        defaults, dsize, data = u(64), u(68), u(72)
        if fsize % 12 or dsize % 12 or max(fields+fsize, defaults+dsize, data, strings) > len(b):
            raise ValueError('Invalid metadata table bounds')
        fd = {u(i): u(i+8) for i in range(defaults, defaults+dsize, 12)}
        arrays = {}
        wanted = {'$$field-2801', '$$field-2802', '$$field-2814', '$$field-2815'}
        for idx, off in enumerate(range(fields, fields+fsize, 12)):
            start = strings + u(off)
            if start >= len(b): raise ValueError('Invalid metadata string offset')
            end = b.index(0, start)
            name = b[start:end].decode('utf8')
            if name in wanted and idx in fd:
                start = data + fd[idx]
                arr = b[start:start+64]
                if len(arr) != 64: raise ValueError('Truncated key array')
                if name in arrays: raise ValueError('Ambiguous key array')
                arrays[name] = arr
        def derive(a, c):
            raw = bytes(x ^ y for x, y in zip(arrays[a], arrays[c]))
            encoded = raw.split(chr(0xe44f).encode('utf8'), 1)[0]
            return base64.b64decode(encoded, validate=True)
        try:
            self.key = derive('$$field-2801', '$$field-2802')
            self.iv = derive('$$field-2814', '$$field-2815')
        except (KeyError, ValueError) as e:
            raise ValueError('Unsupported SF2 metadata constants') from e
        if len(self.key) != 32 or len(self.iv) != 16:
            raise ValueError('Unexpected AES key/IV length')
        self.metadata_sha256 = hashlib.sha256(b).hexdigest()

    def decode(self, data):
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives.padding import PKCS7
        raw = base64.b64decode(b''.join(data.split()), validate=True)
        if not raw or len(raw) % 16: raise ValueError('Not an AES block stream')
        cipher = Cipher(algorithms.AES(self.key), modes.CBC(self.iv)).decryptor()
        padded = cipher.update(raw) + cipher.finalize()
        unpad = PKCS7(128).unpadder()
        result = unpad.update(padded) + unpad.finalize()
        structured_text(result)
        return result


def decode_asset(data, profile=None):
    """Return (bytes, codec) only for validated structured documents.

    Original bytes are never overwritten. Decompression is bounded.
    """
    if len(data) > MAX_BYTES: return None
    try:
        structured_text(data)
        return data, 'plain'
    except (UnicodeError, ValueError, ET.ParseError):
        pass
    if data.startswith(b'BZh') or data.startswith(b'\x1f\x8b'):
        import io
        opener = bz2.BZ2File if data.startswith(b'BZh') else gzip.GzipFile
        try:
            with opener(io.BytesIO(data)) as stream: raw = stream.read(MAX_BYTES+1)
            if len(raw) <= MAX_BYTES:
                structured_text(raw)
                return raw, 'bzip2' if data.startswith(b'BZh') else 'gzip'
        except (OSError, EOFError, ValueError, UnicodeError, ET.ParseError):
            pass
    if profile:
        try: return profile.decode(data), profile.name
        except (ValueError, UnicodeError, ET.ParseError): pass
    return None
