"""Shared helpers for the BSDS-V49 test-suite.

The tests only exercise pure-Python components (streams, crypto, message
codecs and data loaders); they never open a real network connection or
require a game client.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def make_stream(data=b""):
    """Return a fresh :class:`ByteStream` over *data*."""
    from Classes.ByteStream import ByteStream

    return ByteStream(bytes(data))


def stream_bytes(stream):
    """Return the bytes currently stored in *stream*."""
    return bytes(stream.messagePayload)


def encode_vint(value):
    """Encode a single signed VInt and return its bytes."""
    stream = make_stream()
    stream.writeVInt(value)
    return stream_bytes(stream)


def build_stream(*operations):
    """Build a payload by calling ``(stream, value)`` pairs in order."""
    stream = make_stream()
    for method, value in operations:
        method(stream, value)
    return stream_bytes(stream)
