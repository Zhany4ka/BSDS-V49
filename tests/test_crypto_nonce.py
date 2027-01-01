import os
import unittest
from hashlib import blake2b

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Crypto import Nonce


class NonceTests(unittest.TestCase):
    def test_random_nonce_has_protocol_length(self):
        nonce = Nonce()
        self.assertEqual(len(nonce), 24)
        self.assertEqual(len(bytes(nonce)), 24)
        self.assertEqual(Nonce.LENGTH, 24)

    def test_explicit_nonce_is_preserved(self):
        raw = bytes(range(24))
        self.assertEqual(bytes(Nonce(raw)), raw)

    def test_random_nonces_differ(self):
        self.assertNotEqual(bytes(Nonce()), bytes(Nonce()))

    def test_derived_nonce_matches_blake2b_layout(self):
        client_key = bytes(range(32))
        server_key = bytes(reversed(range(32)))
        expected = blake2b(client_key + server_key, digest_size=24).digest()
        self.assertEqual(bytes(Nonce(clientKey=client_key, serverKey=server_key)), expected)

    def test_derived_nonce_includes_prefix(self):
        client_key = b"c" * 32
        server_key = b"s" * 32
        prefix = b"p" * 24
        expected = blake2b(prefix + client_key + server_key, digest_size=24).digest()
        self.assertEqual(
            bytes(Nonce(prefix, clientKey=client_key, serverKey=server_key)),
            expected,
        )

    def test_key_order_matters(self):
        first = bytes(Nonce(clientKey=b"a" * 32, serverKey=b"b" * 32))
        second = bytes(Nonce(clientKey=b"b" * 32, serverKey=b"a" * 32))
        self.assertNotEqual(first, second)

    def test_increment_adds_two_little_endian(self):
        nonce = Nonce(bytes(24))
        nonce.increment()
        self.assertEqual(bytes(nonce)[:2], b"\x02\x00")
        nonce.increment()
        self.assertEqual(bytes(nonce)[:2], b"\x04\x00")

    def test_increment_carries_into_next_byte(self):
        nonce = Nonce(b"\xfe" + bytes(23))
        nonce.increment()
        self.assertEqual(bytes(nonce)[:2], b"\x00\x01")

    def test_increment_wraps_modulo_192_bits(self):
        nonce = Nonce(b"\xff" * 24)
        nonce.increment()
        self.assertEqual(bytes(nonce), b"\x01" + bytes(23))
        self.assertEqual(len(nonce), 24)

    def test_many_increments(self):
        nonce = Nonce(bytes(24))
        for _ in range(100):
            nonce.increment()
        self.assertEqual(int.from_bytes(bytes(nonce), "little"), 200)

    def test_invalid_key_lengths_are_rejected(self):
        for client_key, server_key in (
            (b"x" * 31, b"y" * 32),
            (b"x" * 32, b"y" * 31),
            (b"", b"y" * 32),
            (b"x" * 33, b"y" * 33),
        ):
            with self.subTest(client=len(client_key), server=len(server_key)):
                with self.assertRaises(ValueError):
                    Nonce(clientKey=client_key, serverKey=server_key)

    def test_missing_server_key_is_rejected(self):
        with self.assertRaises(ValueError):
            Nonce(clientKey=b"x" * 32)

    def test_invalid_nonce_lengths_are_rejected(self):
        with self.assertRaises(ValueError):
            Nonce(b"short")
        with self.assertRaises(ValueError):
            Nonce(b"short", clientKey=b"x" * 32, serverKey=b"y" * 32)

    def test_os_urandom_nonce(self):
        raw = os.urandom(24)
        self.assertEqual(bytes(Nonce(raw)), raw)


if __name__ == "__main__":
    unittest.main()
