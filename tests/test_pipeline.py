import base64
import bz2
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7
from fr import assets, dumpcs, index, xrefs
from fr.decoders import SF2Decoder, decode_asset
from fr.query import Build


class DecoderTests(unittest.TestCase):
    def profile(self):
        p = SF2Decoder.__new__(SF2Decoder)
        p.key = bytes(range(32))
        p.iv = bytes(range(16))
        return p

    def encrypt(self, data, p):
        pad = PKCS7(128).padder()
        padded = pad.update(data) + pad.finalize()
        enc = Cipher(algorithms.AES(p.key), modes.CBC(p.iv)).encryptor()
        return base64.b64encode(enc.update(padded) + enc.finalize())

    def test_aes_xml_and_wrong_key(self):
        p = self.profile()
        xml = '<Perks><Perk Name="Кобра" /></Perks>'.encode()
        cipher = self.encrypt(xml, p)
        self.assertEqual(decode_asset(cipher, p), (xml, p.name))
        p.key = b'x' * 32
        self.assertIsNone(decode_asset(cipher, p))

    def test_valid_padding_without_valid_document_is_rejected(self):
        p = self.profile()
        self.assertIsNone(decode_asset(self.encrypt(b'not xml or json', p), p))

    def test_compression_and_bom(self):
        xml = b'\xef\xbb\xbf<Root />'
        self.assertEqual(decode_asset(xml), (xml, 'plain'))
        self.assertEqual(decode_asset(bz2.compress(xml)), (xml, 'bzip2'))
        self.assertIsNone(decode_asset(b'BZh damaged'))

    def test_utf8_sample_boundary(self):
        self.assertEqual(assets.classify_text(b'a' * 4095 + 'я'.encode()), 'text')

    def test_unknown_is_not_claimed_encrypted(self):
        self.assertEqual(assets.classify_text(base64.b64encode(bytes(range(256))*32)), 'encoded_unknown')

    def test_invalid_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, 'meta'); p.write_bytes(b'x' * 200)
            with self.assertRaises(ValueError): SF2Decoder(p)


class ReferenceTests(unittest.TestCase):
    def scan(self, instructions, methods=(0x1000,)):
        code = struct.pack('<' + 'I'*len(instructions), *instructions)
        empty = np.array([], dtype=np.int64)
        with patch('fr.xrefs._exec_segment', return_value=(0x1000, code)), patch('fr.xrefs._relative_relocs', return_value=(empty, empty)):
            return xrefs.scan('unused', list(methods), {0x1020: 'correct'})[0]

    def test_valid_pair(self):
        self.assertEqual(self.scan([0x90000000, 0xF9401001]), {(0x1000, 'correct')})

    def test_overwritten_register(self):
        self.assertEqual(self.scan([0x90000000, 0xAA0103E0, 0xF9401001]), set())

    def test_method_boundary(self):
        self.assertEqual(self.scan([0x90000000, 0xF9401001], (0x1000, 0x1004)), set())

    def test_call_boundary(self):
        self.assertEqual(self.scan([0x90000000, 0x94000004, 0xF9401001]), set())


class QueryTests(unittest.TestCase):
    def test_decoded_config_provenance_and_original(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'text_assets').mkdir(); (root/'decoded_assets').mkdir()
            (root/'text_assets/a').write_text('cipher')
            (root/'decoded_assets/a').write_text('<Root />')
            con = index.create(root/'index.sqlite')
            con.execute('INSERT INTO text_assets VALUES(?,?,?,?)', ('config', 'a', 6, 'text'))
            con.execute('INSERT INTO config_details VALUES(?,?)', ('a', json.dumps({'decoded_file': 'a', 'codec': 'test'})))
            con.commit(); con.close()
            with Build(root) as b:
                self.assertEqual(b.read_config('config'), '<Root />')
                self.assertEqual(b.config_details('a')['codec'], 'test')
                with self.assertRaises(ValueError): b.read_config('a', -1)
            self.assertEqual((root/'text_assets/a').read_text(), 'cipher')

    def test_missing_database_not_created(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(Exception): Build(d)
            self.assertFalse(Path(d, 'index.sqlite').exists())

    def test_enum_values_and_nested_type(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, 'dump.cs')
            path.write_text('// Image 0: Root.dll - 0\n// Namespace: \npublic enum Foo.State // TypeDefIndex: 0\n{\n\tpublic int value__; // 0x0\n\tpublic const Foo.State READY = 2;\n}\n')
            _, types = dumpcs.parse(path)
            self.assertEqual(types[0]['fields'][1]['name'], 'READY = 2')


if __name__ == '__main__': unittest.main()
