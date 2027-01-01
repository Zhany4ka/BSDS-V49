import contextlib
import io
import socket
import unittest
from unittest import mock

from tests.support import REPO_ROOT, make_stream, stream_bytes  # noqa: F401

from Classes.ClientsManager import ClientsManager
from Classes.Connection import Connection
from Classes.Errors import CryptoError
from Classes.Messaging import Messaging


class RecordingSocket:
    def __init__(self, data=b"", timeout=False, close_error=None):
        self.buffer = bytearray(data)
        self.timeout = timeout
        self.close_error = close_error
        self.closed = False
        self.close_calls = 0
        self.sent = []
        self.timeouts = []

    def recv(self, count):
        if not self.buffer:
            if self.timeout:
                raise TimeoutError("idle")
            return b""
        chunk = bytes(self.buffer[:count])
        del self.buffer[:count]
        return chunk

    def settimeout(self, value):
        self.timeouts.append(value)

    def send(self, data):
        self.sent.append(bytes(data))

    def close(self):
        self.close_calls += 1
        self.closed = True
        if self.close_error is not None:
            raise self.close_error


class ScriptedSocket:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.closed = False
        self.sent = []

    def recv(self, count):
        if not self.chunks:
            return b""
        return self.chunks.pop(0)

    def send(self, data):
        self.sent.append(bytes(data))

    def close(self):
        self.closed = True


class IdentityCrypto:
    def decryptClient(self, packetID, payload):
        return bytes(payload)


def make_frame(messageType, payload=b""):
    header = (
        messageType.to_bytes(2, "big")
        + len(payload).to_bytes(3, "big")
        + b"\x00\x00"
    )
    return header + payload


def run_connection(connection, timeout=5):
    connection.start()
    connection.join(timeout)
    if connection.is_alive():
        connection.client.close()
        raise AssertionError("connection thread did not stop in time")


class RecvExactTests(unittest.TestCase):
    def test_reassembles_fragmented_chunks(self):
        connection = Connection(ScriptedSocket([b"\x01", b"\x02\x03", b"\x04"]), ("127.0.0.1", 1))
        self.assertEqual(connection._recv_exact(4), b"\x01\x02\x03\x04")

    def test_eof_before_count_returns_none(self):
        connection = Connection(ScriptedSocket([b"\x01"]), ("127.0.0.1", 1))
        self.assertIsNone(connection._recv_exact(4))

    def test_zero_count_is_empty_and_does_not_read(self):
        connection = Connection(ScriptedSocket([]), ("127.0.0.1", 1))
        self.assertEqual(connection._recv_exact(0), b"")

    def test_public_recv_returns_empty_bytes_on_eof(self):
        connection = Connection(ScriptedSocket([b"\x01"]), ("127.0.0.1", 1))
        self.assertEqual(connection.recv(4), b"")


class ConnectionLifecycleTests(unittest.TestCase):
    def setUp(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def tearDown(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def test_clean_disconnect_closes_socket_and_logs(self):
        sock = RecordingSocket()
        connection = Connection(sock, ("127.0.0.1", 5000))
        with self.assertLogs("bsds.connection", level="INFO") as captured:
            run_connection(connection)
        self.assertTrue(sock.closed)
        self.assertIn("disconnected", "\n".join(captured.output))
        self.assertEqual(sock.timeouts, [Connection.IDLE_TIMEOUT_SECONDS])

    def test_eof_mid_header_is_treated_as_disconnect(self):
        sock = RecordingSocket(b"\x00\x01\x00")
        connection = Connection(sock, ("127.0.0.1", 5000))
        with self.assertLogs("bsds.connection", level="INFO"):
            run_connection(connection)
        self.assertTrue(sock.closed)

    def test_eof_mid_payload_is_treated_as_disconnect(self):
        sock = RecordingSocket(b"\x27\x74\x00\x00\x05ab")
        connection = Connection(sock, ("127.0.0.1", 5000))
        with self.assertLogs("bsds.connection", level="INFO") as captured:
            run_connection(connection)
        self.assertTrue(sock.closed)
        self.assertIn("mid-packet", "\n".join(captured.output))

    def test_idle_timeout_closes_socket(self):
        sock = RecordingSocket(timeout=True)
        connection = Connection(sock, ("127.0.0.1", 5000))
        with self.assertLogs("bsds.connection", level="INFO") as captured:
            run_connection(connection)
        self.assertTrue(sock.closed)
        self.assertIn("timed out", "\n".join(captured.output))

    def test_idle_timeout_comes_from_configuration(self):
        sock = RecordingSocket(timeout=True)
        connection = Connection(sock, ("127.0.0.1", 5000))
        import Configuration

        with mock.patch.dict(Configuration.settings, {"IdleTimeoutSeconds": 2.5}), \
                self.assertLogs("bsds.connection", level="INFO") as captured:
            run_connection(connection)
        self.assertEqual(sock.timeouts, [2.5])
        self.assertIn("2.5 seconds", "\n".join(captured.output))

    def test_disconnect_removes_registered_player(self):
        sock = RecordingSocket()
        connection = Connection(sock, ("127.0.0.1", 5000))
        ClientsManager.AddPlayer(connection.player.ID, sock)
        with self.assertLogs("bsds.connection", level="INFO"):
            run_connection(connection)
        self.assertEqual(ClientsManager.GetCount(), 0)

    def test_disconnect_keeps_other_socket_registered_under_same_id(self):
        sock = RecordingSocket()
        other = RecordingSocket()
        connection = Connection(sock, ("127.0.0.1", 5000))
        ClientsManager.AddPlayer(connection.player.ID, other)
        with self.assertLogs("bsds.connection", level="INFO"):
            run_connection(connection)
        self.assertEqual(ClientsManager.GetCount(), 1)
        self.assertIs(ClientsManager.GetAll()[connection.player.ID[1]]["Socket"], other)

    def test_close_is_idempotent(self):
        sock = RecordingSocket()
        connection = Connection(sock, ("127.0.0.1", 5000))
        connection.close()
        connection.close()
        self.assertEqual(sock.close_calls, 1)

    def test_close_ignores_socket_errors(self):
        sock = RecordingSocket(close_error=OSError("already gone"))
        connection = Connection(sock, ("127.0.0.1", 5000))
        connection.close()
        self.assertTrue(sock.closed)

    def test_bad_packet_crypto_error_is_rejected_and_logged(self):
        sock = RecordingSocket(make_frame(10101, b"abcd"))
        connection = Connection(sock, ("127.0.0.1", 5000))
        fake_crypto = mock.Mock()
        fake_crypto.decryptClient.side_effect = CryptoError("bad packet")
        with mock.patch("Classes.Connection.Crypto", return_value=fake_crypto), \
                mock.patch("Classes.Connection.MessageManager.receiveMessage") as receive, \
                self.assertLogs("bsds.connection", level="WARNING") as captured:
            run_connection(connection)
        self.assertTrue(sock.closed)
        receive.assert_not_called()
        self.assertIn("rejected packet 10101", "\n".join(captured.output))

    def test_crypto_initialization_failure_closes_socket(self):
        sock = RecordingSocket()
        connection = Connection(sock, ("127.0.0.1", 5000))
        with mock.patch("Classes.Connection.Crypto", side_effect=RuntimeError("no entropy")), \
                self.assertLogs("bsds.connection", level="ERROR") as captured:
            run_connection(connection)
        self.assertTrue(sock.closed)
        self.assertIn("failed to initialise connection crypto", "\n".join(captured.output))

    def test_unhandled_error_is_logged_and_socket_is_closed(self):
        sock = RecordingSocket(make_frame(10100, b""))
        connection = Connection(sock, ("127.0.0.1", 5000))
        with mock.patch("Classes.Connection.Crypto", side_effect=lambda: IdentityCrypto()), \
                mock.patch(
                    "Classes.Connection.MessageManager.receiveMessage",
                    side_effect=RuntimeError("boom"),
                ), \
                self.assertLogs("bsds.connection", level="ERROR") as captured:
            run_connection(connection)
        self.assertTrue(sock.closed)
        self.assertIn("unhandled error", "\n".join(captured.output))

    def test_thread_is_daemon(self):
        connection = Connection(RecordingSocket(), ("127.0.0.1", 5000))
        self.assertTrue(connection.daemon)


class ConnectionPipelineTests(unittest.TestCase):
    def tearDown(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def test_plaintext_client_hello_receives_server_hello_frame(self):
        server_socket, client_socket = socket.socketpair()
        payload = make_stream()
        for value in (1, 2, 47, 227, 1):
            payload.writeInt(value)
        payload.writeString("hash")
        payload.writeInt(3)
        payload.writeInt(4)
        payload = stream_bytes(payload)
        connection = Connection(server_socket, ("127.0.0.1", 5000))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                connection.start()
                client_socket.sendall(make_frame(10100, payload))
                client_socket.settimeout(5)
                header = b""
                while len(header) < Messaging.HEADER_SIZE:
                    chunk = client_socket.recv(Messaging.HEADER_SIZE - len(header))
                    if not chunk:
                        break
                    header += chunk
                self.assertEqual(len(header), Messaging.HEADER_SIZE)
                messageType, length = Messaging.readHeader(header)
                body = b""
                while len(body) < length:
                    chunk = client_socket.recv(length - len(body))
                    if not chunk:
                        break
                    body += chunk
                self.assertEqual(messageType, 20100)
                self.assertEqual(len(body), length)
                self.assertEqual(length, 28)
                client_socket.close()
                connection.join(5)
            self.assertFalse(connection.is_alive())
            self.assertTrue(connection._closed)
        finally:
            client_socket.close()
            if connection.is_alive():
                connection.client.close()
            with contextlib.suppress(OSError):
                server_socket.close()


if __name__ == "__main__":
    unittest.main()
