"""Full encrypted login flow through a real Connection and socket pair."""

import contextlib
import io
import random
import socket
import unittest

from tests.support import REPO_ROOT, make_stream, stream_bytes  # noqa: F401
from tests.test_crypto_session import SimulatedClient
from tests.test_loginmessage import build_login_payload

from Classes.ClientsManager import ClientsManager
from Classes.Connection import Connection
from Classes.Crypto import Crypto
from Classes.Messaging import Messaging


def make_frame(messageType, payload=b""):
    return (
        messageType.to_bytes(2, "big")
        + len(payload).to_bytes(3, "big")
        + b"\x00\x00"
        + payload
    )


def recv_exact(sock, count):
    data = bytearray()
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise AssertionError(f"socket closed with {count - len(data)} bytes still expected")
        data.extend(chunk)
    return bytes(data)


def read_frame(sock):
    header = recv_exact(sock, Messaging.HEADER_SIZE)
    messageType, length = Messaging.readHeader(header)
    return messageType, recv_exact(sock, length)


class EncryptedConnectionFlowTests(unittest.TestCase):
    def setUp(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def tearDown(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def test_login_handshake_and_keepalive_over_socketpair(self):
        server_socket, client_socket = socket.socketpair()
        template_server = Crypto()
        client = SimulatedClient(template_server, random.Random(11))
        connection = Connection(server_socket, ("127.0.0.1", 6000))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                connection.start()
                client_socket.settimeout(30)

                hello = make_stream()
                for value in (1, 2, 47, 227, 1):
                    hello.writeInt(value)
                hello.writeString("hash")
                hello.writeInt(3)
                hello.writeInt(4)
                client_socket.sendall(make_frame(10100, stream_bytes(hello)))
                messageType, body = read_frame(client_socket)
                self.assertEqual(messageType, 20100)
                self.assertEqual(len(body), 28)

                login_packet = client.login_packet(build_login_payload())
                client_socket.sendall(make_frame(10101, login_packet))

                messageType, body = read_frame(client_socket)
                self.assertEqual(messageType, 20104)
                login_ok_payload = client.open_login_ok(body)
                self.assertGreater(len(login_ok_payload), 100)

                for expected_type in (24101, 24399, 23457):
                    messageType, body = read_frame(client_socket)
                    self.assertEqual(messageType, expected_type)
                    self.assertGreater(len(client.decrypt(body)), 0)

                client_socket.sendall(make_frame(10108, client.encrypt(b"")))
                messageType, body = read_frame(client_socket)
                self.assertEqual(messageType, 20108)
                self.assertEqual(client.decrypt(body), b"")

                messageType, body = read_frame(client_socket)
                self.assertEqual(messageType, 23457)
                self.assertGreater(len(client.decrypt(body)), 0)

                client_socket.close()
                connection.join(10)
            self.assertFalse(connection.is_alive())
            self.assertTrue(connection._closed)
        finally:
            with contextlib.suppress(OSError):
                client_socket.close()
            if connection.is_alive():
                connection.client.close()
            with contextlib.suppress(OSError):
                server_socket.close()


if __name__ == "__main__":
    unittest.main()
