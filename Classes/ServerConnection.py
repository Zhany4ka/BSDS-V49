import socket

import Configuration
from Classes.Connection import Connection
from Classes.ServerLog import get_logger

logger = get_logger("server")


class ServerConnection:
    def __init__(self, address, backlog=5):
        self.address = address
        self.backlog = backlog
        self._stopped = False
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if Configuration.settings.get("DisableNagle", False):
            self.server.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, True)
        self.setupConnection(address)

    def setupConnection(self, address):
        try:
            self.server.bind(address)
            self.server.listen(self.backlog)
            logger.info("listening for new connections on %s:%s", address[0], address[1])
            while not self._stopped:
                try:
                    client_socket, client_address = self.server.accept()
                except OSError:
                    if self._stopped:
                        break
                    raise
                logger.info("new connection from %s:%s", client_address[0], client_address[1])
                Connection(client_socket, client_address).start()
        finally:
            self.close()

    def close(self):
        """Stop accepting connections and close the listening socket once."""
        self._stopped = True
        server = getattr(self, "server", None)
        if server is not None:
            self.server = None
            try:
                server.close()
            except OSError:
                logger.debug("listening socket was already closed")
