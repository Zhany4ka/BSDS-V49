class StreamUnderflowError(EOFError):
    """Raised when a stream read would extend past the end of the payload."""


class CryptoError(ValueError):
    """Raised when a handshake or encrypted packet cannot be processed."""
