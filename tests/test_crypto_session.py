"""End-to-end crypto tests with a simulated game client.

The client side is implemented with the same TweetNaCl primitives the game
client uses.  These tests exercise the exact nonce/key layout the server
expects without needing the proprietary client binary.
"""

import random
import unittest
from hashlib import blake2b

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Crypto import Crypto
from Classes.TweetnaclCrypto.tweetnacl import (
    crypto_box_curve25519xsalsa20poly1305_tweet_beforenm,
    crypto_scalarmult_curve25519_tweet_base,
    crypto_secretbox_xsalsa20poly1305_tweet,
    crypto_secretbox_xsalsa20poly1305_tweet_open,
)


def increment_nonce(nonce):
    return ((int.from_bytes(nonce, "little") + 2) & ((1 << 192) - 1)).to_bytes(24, "little")


def seal(plaintext, nonce, key):
    message = bytearray(32) + bytearray(plaintext)
    ciphertext = bytearray(len(message))
    crypto_secretbox_xsalsa20poly1305_tweet(ciphertext, message, len(message), nonce, key)
    return bytes(ciphertext[16:])


def open_sealed(ciphertext, nonce, key):
    data = bytearray(16) + bytearray(ciphertext)
    message = bytearray(len(data))
    result = crypto_secretbox_xsalsa20poly1305_tweet_open(message, data, len(data), nonce, key)
    if result != 0:
        raise AssertionError("secretbox authentication failed")
    return bytes(message[32:])


class SimulatedClient:
    """Client-side counterpart of :class:`Classes.Crypto.Crypto`."""

    def __init__(self, server, rng):
        self.server = server
        self.rng = rng
        self.server_public = bytearray(32)
        crypto_scalarmult_curve25519_tweet_base(self.server_public, server.server_private_key)
        self.client_private = rng.randbytes(32)
        self.client_public = bytearray(32)
        crypto_scalarmult_curve25519_tweet_base(self.client_public, self.client_private)
        self.box_key = bytearray(32)
        crypto_box_curve25519xsalsa20poly1305_tweet_beforenm(
            self.box_key, bytes(self.server_public), self.client_private
        )
        self.login_nonce = blake2b(
            bytes(self.client_public) + bytes(self.server_public), digest_size=24
        ).digest()
        self.decrypt_nonce = rng.randbytes(24)
        self.encrypt_nonce = None
        self.shared_key = None

    def login_packet(self, inner_payload, prefix=None):
        if prefix is None:
            prefix = self.rng.randbytes(24)
        plaintext = prefix + self.decrypt_nonce + inner_payload
        return bytes(self.client_public) + seal(plaintext, self.login_nonce, self.box_key)

    def open_login_ok(self, ciphertext):
        nonce = blake2b(
            self.decrypt_nonce + bytes(self.client_public) + bytes(self.server_public),
            digest_size=24,
        ).digest()
        plaintext = open_sealed(ciphertext, nonce, self.box_key)
        self.encrypt_nonce = plaintext[:24]
        self.shared_key = plaintext[24:56]
        return plaintext[56:]

    def encrypt(self, payload):
        self.decrypt_nonce = increment_nonce(self.decrypt_nonce)
        return seal(payload, self.decrypt_nonce, self.shared_key)

    def decrypt(self, ciphertext):
        self.encrypt_nonce = increment_nonce(self.encrypt_nonce)
        return open_sealed(ciphertext, self.encrypt_nonce, self.shared_key)


class CryptoSessionTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(20260101)
        self.server = Crypto()
        self.client = SimulatedClient(self.server, self.rng)

    def handshake(self, login_payload=b"login-body"):
        self.assertEqual(self.server.decryptClient(10101, self.client.login_packet(login_payload)), login_payload)
        login_ok = self.server.encryptServer(20104, b"login-ok-body")
        self.assertEqual(self.client.open_login_ok(login_ok), b"login-ok-body")

    def test_plaintext_hello_packets_are_untouched(self):
        self.assertEqual(self.server.decryptClient(10100, b"client-hello"), b"client-hello")
        self.assertEqual(self.server.encryptServer(20100, b"server-hello"), b"server-hello")
        self.assertEqual(self.server.encryptServer(20103, b"login-failed"), b"login-failed")

    def test_handshake_and_regular_client_packet(self):
        self.handshake()
        packet = self.client.encrypt(b"end-client-turn")
        self.assertEqual(bytes(self.server.decryptClient(14102, packet)), b"end-client-turn")

    def test_regular_decrypt_drops_padding_and_authenticator(self):
        self.handshake()
        payload = b"exact-payload"
        recovered = self.server.decryptClient(14102, self.client.encrypt(payload))
        self.assertEqual(bytes(recovered), payload)
        self.assertEqual(len(recovered), len(payload))

    def test_regular_server_packets_use_incrementing_nonce(self):
        self.handshake()
        first = self.server.encryptServer(20108, b"first")
        second = self.server.encryptServer(24101, b"second")
        self.assertEqual(self.client.decrypt(first), b"first")
        self.assertEqual(self.client.decrypt(second), b"second")

    def test_multiple_client_packets_use_incrementing_nonce(self):
        self.handshake()
        for index in range(5):
            payload = f"message-{index}".encode()
            packet = self.client.encrypt(payload)
            self.assertEqual(bytes(self.server.decryptClient(14102, packet)), payload)

    def test_both_directions_keep_independent_nonces(self):
        self.handshake()
        for index in range(3):
            self.assertEqual(
                bytes(self.server.decryptClient(14102, self.client.encrypt(f"c{index}".encode()))),
                f"c{index}".encode(),
            )
            self.assertEqual(
                self.client.decrypt(self.server.encryptServer(20108, f"s{index}".encode())),
                f"s{index}".encode(),
            )

    def test_shared_key_is_sent_only_encrypted(self):
        self.handshake()
        self.assertEqual(self.client.shared_key, self.server.shared_encryption_key)
        self.assertNotIn(self.server.shared_encryption_key, self.server.encryptServer(20104, b"x"))

    def test_login_plaintext_prefix_is_accepted(self):
        self.handshake()
        inner = b"payload-after-prefix"
        packet = self.client.login_packet(inner, prefix=bytes(range(24)))
        self.assertEqual(self.server.decryptClient(10101, packet), inner)

    def test_handshake_payload_is_preserved(self):
        self.handshake(b"")
        self.handshake(b"\x00\x01\x02\x03")


if __name__ == "__main__":
    unittest.main()
