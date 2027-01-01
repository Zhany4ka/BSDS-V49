import threading
import time

import Configuration
from Classes.ClientsManager import ClientsManager
from Classes.Crypto import Crypto
from Classes.Errors import CryptoError
from Classes.Instances.Classes.Player import Player
from Classes.MessageManager import MessageManager
from Classes.Messaging import Messaging
from Classes.ServerLog import get_logger

logger = get_logger("connection")


class Connection(threading.Thread):
    IDLE_TIMEOUT_SECONDS = 7.0

    def __init__(self, socket, address):
        super().__init__(daemon=True)
        self.client = socket
        self.address = address
        self.player = Player()
        self.timeout = time.monotonic()
        self._closed = False

    def _peer(self):
        try:
            return f"{self.address[0]}:{self.address[1]}"
        except (TypeError, IndexError):
            return str(self.address)

    def _recv_exact(self, count):
        """Read exactly *count* bytes; return ``None`` on EOF before that."""
        if count == 0:
            return b''
        data = bytearray()
        while len(data) < count:
            packet = self.client.recv(count - len(data))
            if not packet:
                return None
            data.extend(packet)
        return bytes(data)

    def recv(self, n):
        """Backwards-compatible wrapper returning empty bytes on EOF."""
        data = self._recv_exact(n)
        return b'' if data is None else data

    def close(self):
        """Remove the player from the registry and close the socket once."""
        if self._closed:
            return
        self._closed = True
        try:
            allSockets = ClientsManager.GetAll()
            entry = allSockets.get(self.player.ID[1])
            if entry is not None and entry["Socket"] == self.client:
                ClientsManager.RemovePlayer(self.player.ID)
        except Exception:
            logger.exception("failed to remove player %s from the registry", self.player.ID[1])
        finally:
            try:
                self.client.close()
            except OSError:
                logger.debug("socket for %s was already closed", self._peer())

    def run(self):
        idle_timeout = float(Configuration.settings.get("IdleTimeoutSeconds", self.IDLE_TIMEOUT_SECONDS))
        try:
            cryptoInit = Crypto()
        except Exception:
            logger.exception("failed to initialise connection crypto for %s", self._peer())
            self.close()
            return
        try:
            self.client.settimeout(idle_timeout)
        except (AttributeError, OSError):
            pass
        try:
            while True:
                messageHeader = self._recv_exact(Messaging.HEADER_SIZE)
                if messageHeader is None:
                    logger.info("client %s disconnected", self._peer())
                    break
                headerData = Messaging.readHeader(messageHeader)
                packetID = headerData[0]
                payloadLength = headerData[1]
                packetPayload = self._recv_exact(payloadLength)
                if packetPayload is None:
                    logger.info("client %s closed the connection mid-packet", self._peer())
                    break
                self.timeout = time.monotonic()
                try:
                    packetPayload = cryptoInit.decryptClient(packetID, packetPayload)
                except CryptoError as error:
                    logger.warning("rejected packet %s from %s: %s", packetID, self._peer(), error)
                    break
                MessageManager.receiveMessage(self, packetID, packetPayload, cryptoInit)
                self.timeout = time.monotonic()
        except TimeoutError:
            logger.info(
                "client %s timed out after %.1f seconds",
                self._peer(), idle_timeout,
            )
        except (ConnectionError, OSError) as error:
            logger.info("connection with %s failed: %s", self._peer(), error)
        except Exception:
            logger.exception("unhandled error while serving %s", self._peer())
        finally:
            self.close()
