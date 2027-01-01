# Development guide

## Environment

- Python 3.10 or newer (the suite is run locally on 3.14).
- No third-party packages are required. The tests use `unittest` only.
- Keep new code compatible with Python 3.10: no `match` with newer-only
  features, no `tomllib`, and avoid standard-library APIs removed after 3.10.

Run the suite from the repository root:

```powershell
python scripts/run_tests.py
python -m unittest tests.test_bytestream_vint -v
```

## Conventions

- Wire-format and message classes keep the existing camelCase method names
  (`readVInt`, `writeBytes`, `getMessageType`, ...); those names are the
  protocol vocabulary used across the codebase.
- New helpers use snake_case (`CsvTable.iter_rows`, `ServerLog.get_logger`).
- Writers must update `offset` and, when implemented, the checksum. Readers
  must call `_require(n)` before indexing payload bytes so malformed input
  raises `StreamUnderflowError` instead of `IndexError`.
- Do not use real credentials, private IP addresses or local absolute paths
  in code, tests, docs or fixtures. Use `127.0.0.1`, `localhost`, or
  documentation addresses from RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`,
  `203.0.113.0/24`) and temporary directories.
- Tests must not open external connections, require a game client or depend
  on wall-clock timing beyond bounded thread joins.

## Adding a message

1. Create a class under `Classes/Packets/Client/...` or
   `Classes/Packets/Server/...` that subclasses `PiranhaMessage`.
2. Implement `getMessageType()` and `getMessageVersion()`.
3. Client messages implement `decode()` and
   `execute(message, calling_instance, fields, cryptoInit)`.
   Server messages implement `encode(fields)` or `encode(fields, player)`.
4. Register the class in `LogicLaserMessageFactory.messagesList`. Remove the
   string placeholder if there was one.
5. Update the relevant field dump names and add a test that builds a payload
   with `ByteStream` and asserts decoded fields, or encodes fields and checks
   the bytes. `tests/test_client_messages.py` and
   `tests/test_server_messages.py` show both styles.

The registry test verifies that implemented classes report the id they are
registered under and that their direction matches the id range.

## Adding a command

1. Subclass `LogicCommand` (or `LogicServerCommand` for server commands) under
   `Classes/Commands/`.
2. Implement `decode(calling_instance)` (one argument: the stream to read
   from), `execute(calling_instance, fields, cryptoInit)` if the command has
   behaviour, and `getCommandType()`.
3. For server commands, write the shared command header with
   `LogicServerCommand.addCommand(self, fields)` so the encode side matches
   `LogicServerCommand.decode`.
4. Register the class in `LogicCommandManager.commandsList`.
5. Extend `tests/test_logiccommand.py` or add a test module that decodes a
   full `EndClientTurnMessage` payload and checks the fields and any response
   frame.

## Working with the network layer

`Connection` is tested with scripted sockets (fragmented header/payload reads,
EOF, timeouts, crypto errors) and with a real `socket.socketpair()` for one
plaintext ClientHello round trip. `ServerConnection` is tested with a fake
listening socket patched in place of `socket.socket`. Follow the same pattern
instead of opening fixed ports in tests.

## Assets

`Classes/Files/CsvTable.py` is the single CSV reader. A loader is a thin
wrapper over `iter_rows(name, assets_dir)` that keeps only the rows it needs.
Tests create small temporary CSV files and pass their directory as
`assets_dir`; do not add game assets to the repository.

## Compatibility notes

- `Classes/TweetnaclCrypto/tweetnacl.py` is vendored pure Python. The
  `Int.__int__` override returns a plain `int` because Python 3.14 warns about
  (and will eventually reject) returning a subclass from `__int__`.
- `Classes/TweetnaclCrypto/setup.py` is a legacy C-extension build script
  that imports the removed `distutils` module. It is not used by the server
  and is excluded from the import smoke test.
- ByteStream stores its payload as a `bytearray`. Code that concatenates the
  buffer should use `bytes(stream.messagePayload)` when a `bytes` object is
  required by an external API.
