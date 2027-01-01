import random
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Crypto import Crypto
from Classes.Errors import CryptoError
from Classes.TweetnaclCrypto.tweetnacl import crypto_secretbox_xsalsa20poly1305_tweet
from tests.test_crypto_session import SimulatedClient


class CryptoErrorTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(7)
        self.server = Crypto()
        self.client = SimulatedClient(self.server, self.rng)

    def handshake(self):
        login = self.client.login_packet(b"login")
        self.assertEqual(self.server.decryptClient(10101, login), b"login")
        login_ok = self.server.encryptServer(20104, b"ok")
        self.assertEqual(self.client.open_login_ok(login_ok), b"ok")

    def test_short_login_payload_is_rejected(self):
        for payload in (b"", b"x" * 31):
            with self.subTest(length=len(payload)):
                with self.assertRaises(CryptoError):
                    self.server.decryptClient(10101, payload)

    def test_login_with_bad_authentication_is_rejected(self):
        packet = bytearray(self.client.login_packet(b"login"))
        packet[-1] ^= 0x01
        with self.assertRaises(CryptoError):
            self.server.decryptClient(10101, bytes(packet))

    def test_login_plaintext_without_nonce_header_is_rejected(self):
        plaintext = self.rng.randbytes(24)  # shorter than the 48-byte header
        sealed = bytearray(32) + bytearray(plaintext)
        ciphertext = bytearray(len(sealed))
        crypto_secretbox_xsalsa20poly1305_tweet(
            ciphertext, sealed, len(sealed), self.client.login_nonce, self.client.box_key
        )
        packet = bytes(self.client.client_public) + bytes(ciphertext[16:])
        with self.assertRaises(CryptoError):
            self.server.decryptClient(10101, packet)

    def test_tampered_regular_packet_is_rejected(self):
        self.handshake()
        packet = bytearray(self.client.encrypt(b"payload"))
        packet[0] ^= 0x80
        with self.assertRaises(CryptoError):
            self.server.decryptClient(14102, bytes(packet))

    def test_truncated_regular_packet_is_rejected(self):
        self.handshake()
        with self.assertRaises(CryptoError):
            self.server.decryptClient(14102, b"")

    def test_server_encryption_before_handshake_is_rejected(self):
        for message_type in (20104, 20108, 24101):
            with self.subTest(message_type=message_type):
                with self.assertRaises(CryptoError):
                    self.server.encryptServer(message_type, b"payload")

    def test_plaintext_server_messages_work_before_handshake(self):
        self.assertEqual(self.server.encryptServer(20100, b"hello"), b"hello")
        self.assertEqual(self.server.encryptServer(20103, b"failed"), b"failed")

    def test_encryption_works_after_failed_handshake_attempt(self):
        with self.assertRaises(CryptoError):
            self.server.decryptClient(10101, b"short")
        self.handshake()

    def test_wrong_client_nonce_does_not_decrypt(self):
        self.handshake()
        # Encrypt with a nonce that is two ahead, but tell the server to skip
        # an extra increment, so the authentication must fail.
        self.server.decryptNonce.increment()
        packet = self.client.encrypt(b"payload")
        with self.assertRaises(CryptoError):
            self.server.decryptClient(14102, packet)


if __name__ == "__main__":
    unittest.main()
