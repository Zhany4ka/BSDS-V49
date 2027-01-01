# Configuration

Server settings live in [Configuration.py](../Configuration.py) as
`DEFAULT_SETTINGS`. The module-level `settings` dictionary is created by
`validate_settings()` at import time.

| Key | Default | Type | Meaning |
| --- | --- | --- | --- |
| `Host` | `127.0.0.1` | non-empty string | Interface passed to `bind()` |
| `Port` | `9339` | int, 1..65535 | TCP port |
| `DisableNagle` | `True` | bool | Set `TCP_NODELAY` on the listening socket |
| `PrintEnabled` | `True` | bool | Dump decoded packet fields to stdout |
| `IdleTimeoutSeconds` | `7.0` | positive number | Socket timeout for an idle connection |
| `LogLevel` | `INFO` | string | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` |

## Validation

`Configuration.validate_settings(values=None)` accepts a partial dictionary,
merges it over the defaults and returns a fresh, fully populated dictionary.
It does not mutate its input. Rules:

- Unknown keys are rejected: `{"PrintEnable": False}` raises `ValueError`.
- `DisableNagle` and `PrintEnabled` must be actual `bool` values, not 0/1.
- `Host` must be a non-empty string; surrounding whitespace is removed.
- `Port` must be an `int` (not a bool or float) between 1 and 65535.
- `IdleTimeoutSeconds` must be a positive number; it is normalised to float.
- `LogLevel` is case-insensitive and stored upper-case.

Invalid input raises `ValueError` (or `TypeError` when the whole argument is
not a dictionary).

```python
import Configuration

Configuration.settings.update(Configuration.validate_settings({
    "Host": "127.0.0.1",
    "Port": 9444,
    "IdleTimeoutSeconds": 10,
    "LogLevel": "DEBUG",
}))
```

If you replace the whole `Configuration.settings` dictionary rather than
updating it, keep all six keys present.

## Command line

`Core.py` uses `Classes/CommandLine.py`:

```powershell
python Core.py
python Core.py --port 9444
python Core.py --host 0.0.0.0 --idle-timeout 30 --log-level DEBUG
python Core.py --no-print
```

| Flag | Settings key |
| --- | --- |
| `--host` | `Host` |
| `--port` | `Port` |
| `--idle-timeout` | `IdleTimeoutSeconds` |
| `--no-print` | sets `PrintEnabled` to `False` |
| `--log-level` | `LogLevel` |

Flags override the current in-memory settings; other values keep their current
values. Invalid values are reported as usage errors (exit code 2) before any
socket is created. `--version` and `--help` exit with code 0.

## Binding safety

The default `127.0.0.1` only accepts connections from the same machine. Using
`--host 0.0.0.0` (or any non-loopback address) prints a warning from
`bsds.core`; this is intentional. See [SECURITY.md](SECURITY.md).

## Logging

`Core.main()` calls `Classes.ServerLog.configure(settings["LogLevel"])`. The
server logger is named `bsds`; component loggers are `bsds.server`,
`bsds.connection`, `bsds.core`, `bsds.messages`, `bsds.messaging`,
`bsds.factory`, `bsds.commands` and `bsds.turn`. Message/command creation and
decoded command names are logged at `DEBUG`; disconnect and lifecycle events
at `INFO`; rejected packets at `WARNING`; unhandled errors at `ERROR`.
