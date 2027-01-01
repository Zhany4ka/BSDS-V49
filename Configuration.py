import math

# Server configuration.
#
# DisableNagle: reduce delay and improve performance between client and server,
#               at the cost of more small packets.
# Host/Port: listening address.  The loopback default keeps a development
#            server off the local network; use "0.0.0.0" explicitly to accept
#            connections from other devices.
# IdleTimeoutSeconds: close a connection that sends nothing for this long.
# LogLevel: DEBUG, INFO, WARNING, ERROR or CRITICAL.
DEFAULT_SETTINGS = {
    "DisableNagle": True,
    "PrintEnabled": True,
    "Host": "127.0.0.1",
    "Port": 9339,
    "IdleTimeoutSeconds": 7.0,
    "LogLevel": "INFO",
}

_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def validate_settings(values=None):
    """Merge *values* over the defaults and validate the result.

    Unknown keys are rejected so typos such as ``PrintEnable`` do not fail
    silently.  Passing ``None`` returns a fresh copy of the defaults.
    """
    if values is None:
        values = {}
    if not isinstance(values, dict):
        raise TypeError(f"configuration must be a dict, got {type(values).__name__}")
    unknown = sorted(set(values) - set(DEFAULT_SETTINGS))
    if unknown:
        raise ValueError(f"unknown configuration key(s): {', '.join(map(str, unknown))}")

    merged = dict(DEFAULT_SETTINGS)
    merged.update(values)

    for key in ("DisableNagle", "PrintEnabled"):
        if not isinstance(merged[key], bool):
            raise ValueError(f"{key} must be a bool, got {type(merged[key]).__name__}")

    host = merged["Host"]
    if not isinstance(host, str) or not host.strip():
        raise ValueError(f"Host must be a non-empty string, got {host!r}")

    port = merged["Port"]
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError(f"Port must be an integer between 1 and 65535, got {port!r}")

    idle = merged["IdleTimeoutSeconds"]
    if (
        isinstance(idle, bool)
        or not isinstance(idle, (int, float))
        or not math.isfinite(idle)
        or idle <= 0
    ):
        raise ValueError(f"IdleTimeoutSeconds must be a positive number, got {idle!r}")

    log_level = merged["LogLevel"]
    if not isinstance(log_level, str) or log_level.upper() not in _LOG_LEVELS:
        raise ValueError(f"LogLevel must be one of {', '.join(_LOG_LEVELS)}, got {log_level!r}")

    return {
        "DisableNagle": merged["DisableNagle"],
        "PrintEnabled": merged["PrintEnabled"],
        "Host": host.strip(),
        "Port": port,
        "IdleTimeoutSeconds": float(idle),
        "LogLevel": log_level.upper(),
    }


settings = validate_settings()
