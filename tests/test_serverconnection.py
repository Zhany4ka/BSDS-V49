import socket
import unittest
from unittest import mock

from tests.support import REPO_ROOT  # noqa: F401

import Configuration
from Classes.ServerConnection import ServerConnection


class StopAccept(Exception):
    pass


class FakeListenSocket:
    def __init__(self, accepts=()):
        self.accepts = list(accepts)
        self.bind_address = None
        self.listen_backlogs = []
        self.options = []
        self.closed = False
        self.close_calls = 0

    def setsockopt(self, level, option, value):
        self.options.append((level, option, value))

    def bind(self, address):
        self.bind_address = address

    def listen(self, backlog=-1):
        self.listen_backlogs.append(backlog)

    def accept(self):
        if self.accepts:
            return self.accepts.pop(0)
        raise StopAccept()

    def close(self):
        self.closed = True
        self.close_calls += 1


class FakeConnection:
    def __init__(self, socket, address):
        self.socket = socket
        self.address = address
        self.started = False

    def start(self):
        self.started = True


class ServerConnectionTests(unittest.TestCase):
    def make_server(self, fake_socket, accepts):
        fake_socket.accepts = list(accepts)
        with mock.patch("Classes.ServerConnection.socket.socket", return_value=fake_socket), \
                mock.patch("Classes.ServerConnection.Connection"):
            with self.assertRaises(StopAccept):
                ServerConnection(("127.0.0.1", 9339))
        return fake_socket

    def test_bind_listen_once_and_dispatch(self):
        fake = FakeListenSocket()
        client = object()
        fake.accepts = [(client, ("127.0.0.1", 51000))]
        with mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection") as connection_class, \
                self.assertLogs("bsds.server", level="INFO") as captured:
            with self.assertRaises(StopAccept):
                ServerConnection(("127.0.0.1", 9339), backlog=7)
        self.assertEqual(fake.bind_address, ("127.0.0.1", 9339))
        self.assertEqual(fake.listen_backlogs, [7])
        connection_class.assert_called_once_with(client, ("127.0.0.1", 51000))
        connection_class.return_value.start.assert_called_once_with()
        output = "\n".join(captured.output)
        self.assertIn("listening for new connections on 127.0.0.1:9339", output)
        self.assertIn("new connection from 127.0.0.1:51000", output)

    def test_accept_connections(self):
        fake = FakeListenSocket()
        fake.accepts = []
        self.assertIs(fake.accepts, fake.accepts)
        client_one = object()
        client_two = object()
        fake.accepts = [(client_one, ("127.0.0.1", 1)), (client_two, ("127.0.0.1", 2))]
        with mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection") as connection_class:
            with self.assertRaises(StopAccept):
                ServerConnection(("127.0.0.1", 9339))
        self.assertEqual(
            connection_class.call_args_list,
            [mock.call(client_one, ("127.0.0.1", 1)), mock.call(client_two, ("127.0.0.1", 2))],
        )

    def test_listening_socket_is_closed_when_accept_loop_ends(self):
        fake = FakeListenSocket()
        with mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection"):
            with self.assertRaises(StopAccept):
                ServerConnection(("127.0.0.1", 9339))
        self.assertTrue(fake.closed)
        self.assertEqual(fake.close_calls, 1)

    def test_nagle_is_disabled_when_configured(self):
        fake = FakeListenSocket()
        with mock.patch.dict(Configuration.settings, {"DisableNagle": True}), \
                mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection"):
            with self.assertRaises(StopAccept):
                ServerConnection(("127.0.0.1", 9339))
        self.assertEqual(fake.options, [(socket.IPPROTO_TCP, socket.TCP_NODELAY, True)])

    def test_nagle_is_left_alone_when_disabled(self):
        fake = FakeListenSocket()
        with mock.patch.dict(Configuration.settings, {"DisableNagle": False}), \
                mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection"):
            with self.assertRaises(StopAccept):
                ServerConnection(("127.0.0.1", 9339))
        self.assertEqual(fake.options, [])

    def test_bind_error_closes_socket_without_accepting(self):
        fake = FakeListenSocket()
        fake.bind = mock.Mock(side_effect=OSError("address in use"))
        with mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection"):
            with self.assertRaises(OSError):
                ServerConnection(("127.0.0.1", 9339))
        self.assertTrue(fake.closed)
        self.assertEqual(fake.close_calls, 1)
        self.assertEqual(fake.listen_backlogs, [])

    def test_listen_error_closes_socket(self):
        fake = FakeListenSocket()
        fake.listen = mock.Mock(side_effect=OSError("listen failed"))
        with mock.patch("Classes.ServerConnection.socket.socket", return_value=fake), \
                mock.patch("Classes.ServerConnection.Connection"):
            with self.assertRaises(OSError):
                ServerConnection(("127.0.0.1", 9339))
        self.assertTrue(fake.closed)
        self.assertEqual(fake.close_calls, 1)

    def test_close_is_idempotent(self):
        fake = FakeListenSocket()
        server = object.__new__(ServerConnection)
        server.server = fake
        server._stopped = False
        server.close()
        server.close()
        self.assertTrue(fake.closed)
        self.assertEqual(fake.close_calls, 1)
        self.assertIsNone(server.server)
        self.assertTrue(server._stopped)

    def test_close_ignores_socket_errors(self):
        fake = FakeListenSocket()
        fake.close = mock.Mock(side_effect=OSError("already closed"))
        server = object.__new__(ServerConnection)
        server.server = fake
        server._stopped = False
        server.close()
        self.assertIsNone(server.server)


if __name__ == "__main__":
    unittest.main()
