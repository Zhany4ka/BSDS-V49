import threading


class ClientsManager:
    """Registry of connected players shared by all connection threads."""

    PlayersList = {}
    _lock = threading.RLock()

    @staticmethod
    def _playerKey(playerID):
        if not playerID or len(playerID) < 2:
            raise ValueError(f"player ID must be [high, low], got {playerID!r}")
        return playerID[1]

    @staticmethod
    def AddPlayer(playerID, socket):
        key = ClientsManager._playerKey(playerID)
        with ClientsManager._lock:
            ClientsManager.PlayersList[key] = {"Socket": socket}

    @staticmethod
    def RemovePlayer(PlayerID):
        key = ClientsManager._playerKey(PlayerID)
        with ClientsManager._lock:
            return ClientsManager.PlayersList.pop(key, None) is not None

    @staticmethod
    def GetAll():
        """Return a snapshot; mutating it does not change the registry."""
        with ClientsManager._lock:
            return {key: dict(entry) for key, entry in ClientsManager.PlayersList.items()}

    @staticmethod
    def GetCount():
        with ClientsManager._lock:
            return len(ClientsManager.PlayersList)
