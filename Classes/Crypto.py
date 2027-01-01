from os import urandom
from hashlib import blake2b
from Classes.Errors import CryptoError
from Classes.TweetnaclCrypto.tweetnacl import (
    crypto_secretbox_xsalsa20poly1305_tweet,
    crypto_secretbox_xsalsa20poly1305_tweet_open,
    crypto_scalarmult_curve25519_tweet_base,
    crypto_box_curve25519xsalsa20poly1305_tweet_beforenm,
    )


class Nonce:
    LENGTH = 24
    KEY_LENGTH = 32

    @staticmethod
    def _checkLength(value, expected, name):
        if len(value) != expected:
            raise ValueError(f"{name} must be {expected} bytes, got {len(value)}")
        return value

    def __init__(self, nonce=None, clientKey=None, serverKey=None):
        if clientKey is None:
            if nonce is None:
                self._nonce = urandom(self.LENGTH)
            else:
                self._nonce = self._checkLength(bytes(nonce), self.LENGTH, "nonce")
        else:
            if serverKey is None:
                raise ValueError("serverKey is required when clientKey is given")
            clientKey = self._checkLength(bytes(clientKey), self.KEY_LENGTH, "clientKey")
            serverKey = self._checkLength(bytes(serverKey), self.KEY_LENGTH, "serverKey")
            b2 = blake2b(digest_size=self.LENGTH)
            if nonce is not None:
                b2.update(self._checkLength(bytes(nonce), self.LENGTH, "nonce"))
            b2.update(clientKey)
            b2.update(serverKey)
            self._nonce = b2.digest()

    def __bytes__(self):
        return self._nonce

    def __len__(self):
        return len(self._nonce)

    def increment(self):
        value = (int.from_bytes(self._nonce, 'little') + 2) & ((1 << 192) - 1)
        self._nonce = value.to_bytes(self.LENGTH, 'little')


class Crypto:
    def __init__(self):
        self.server_private_key = bytearray(b'\x9e\xd9n\x05W\xf9\xde\xea\xccy\xb1\xe4;O]\xd9\x19!q\xb9w\xab\xcd\xf6\x0b\xb9\xb9\x16\x8c\x98k\x14')
        self.server_public_key = bytearray(32)
        self.client_public_key = None
        self.session_key = None
        self.shared_encryption_key = bytes(urandom(32))
        self.decryptNonce = None
        self.encryptNonce = Nonce(urandom(24))
        self.nonce = None
        self.s = bytearray(32)

    def decryptClient(self, packet_id, payload):
        payload = bytes(payload)
        if packet_id == 10100:
            return payload
        elif packet_id == 10101:
            return self._decryptLogin(payload)
        elif self.decryptNonce is None:
            return payload
        else:
            self.decryptNonce.increment()
            data = bytearray(16) + bytearray(payload)
            decrypted = bytearray(len(data))
            result = crypto_secretbox_xsalsa20poly1305_tweet_open(
                decrypted, data, len(data), bytes(self.decryptNonce), self.shared_encryption_key
            )
            if result != 0:
                raise CryptoError("client packet failed secretbox authentication")
            # secretbox_open leaves a 32-byte zero prefix (16 bytes of
            # payload padding + the 16-byte authenticator); only the bytes
            # after it are the original client message.
            return bytes(decrypted[32:])

    def _decryptLogin(self, payload):
        if len(payload) < 32:
            raise CryptoError(f"login payload is missing the 32-byte client key (got {len(payload)} bytes)")
        self.client_public_key = bytes(payload[:32])
        body = payload[32:]
        crypto_scalarmult_curve25519_tweet_base(self.server_public_key, self.server_private_key)
        self.nonce = Nonce(clientKey=self.client_public_key, serverKey=self.server_public_key)
        crypto_box_curve25519xsalsa20poly1305_tweet_beforenm(self.s, self.client_public_key, self.server_private_key)
        data = bytearray(16) + bytearray(body)
        decrypted = bytearray(len(data))
        result = crypto_secretbox_xsalsa20poly1305_tweet_open(
            decrypted, data, len(data), bytes(self.nonce), self.s
        )
        if result != 0:
            raise CryptoError("login packet failed secretbox authentication")
        decrypted = decrypted[32:]
        if len(decrypted) < 48:
            raise CryptoError(
                f"login plaintext is too short: expected 24-byte prefix, 24-byte nonce and a payload, "
                f"got {len(decrypted)} bytes"
            )
        self.decryptNonce = Nonce(bytes(decrypted[24:48]))
        return bytes(decrypted[48:])

    def encryptServer(self, packet_id, payload):
        payload = bytes(payload)
        if packet_id == 20100 or packet_id == 20103:
            return payload
        if self.client_public_key is None or self.decryptNonce is None:
            raise CryptoError("cannot encrypt a server packet before the client handshake is complete")
        if packet_id == 20104:
            nonce = Nonce(bytes(self.decryptNonce), clientKey=self.client_public_key, serverKey=self.server_public_key)
            payload = bytes(self.encryptNonce) + self.shared_encryption_key + payload
            payload = bytearray(32) + bytearray(payload)
            encrypted = bytearray(len(payload))
            crypto_secretbox_xsalsa20poly1305_tweet(encrypted, payload, len(payload), bytes(nonce), self.s)
            return bytes(encrypted[16:])
        else:
            self.encryptNonce.increment()
            payload = bytearray(32) + bytearray(payload)
            encrypted = bytearray(len(payload))
            crypto_secretbox_xsalsa20poly1305_tweet(encrypted, payload, len(payload), bytes(self.encryptNonce), self.shared_encryption_key)
            return bytes(encrypted[16:])
